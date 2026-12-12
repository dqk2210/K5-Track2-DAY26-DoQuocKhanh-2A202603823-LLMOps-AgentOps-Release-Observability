"""CLI của lab Day26. Chạy từ thư mục gốc repo:  python src/run.py <lệnh> [tuỳ chọn]

Lệnh:
  init                         Đăng ký release/bundles/v1.yaml làm version production đầu tiên
  status                       Xem version, nhãn production và vài dòng audit gần nhất
  eval   --bundle PATH         Chạy offline eval một bundle trên bộ ticket của bạn (hoặc --label production)
  gate   --baseline R --candidate R   Chạy gate trên hai report đã có
  ci     --candidate PATH      Eval production + candidate rồi gate (không promote) — dùng trong GitHub Actions
  release --candidate PATH     Eval -> gate -> promote/chặn/tạm dừng -> ghi audit
  make-fault                   Sinh hotfix của đồng nghiệp: release/bundles/v3-hotfix.yaml (CP5)
  diff   --a PATH --b PATH     So sánh hai bundle
  rollback --to-version N --reason ... --ticket ...
  drift                        (Bonus) PSI giữa bộ ticket của bạn và dữ liệu mùa cao điểm
"""

import argparse
import difflib
import json
import sys
from pathlib import Path

from lab import config
from lab.bundle import diff_bundles, load_bundle, save_bundle
from lab.data import load_tickets, select_for_student
from lab.evaluate import evaluate, format_metrics, save_report
from lab.registry import LocalRegistry

EXIT = {"PASS": 0, "FAIL": 1, "INCONCLUSIVE": 2}


def _registry(args) -> LocalRegistry:
    return LocalRegistry(config.REGISTRY_PATH, mirror_langfuse=not getattr(args, "no_trace", False))


def _tracer(args):
    from lab.tracing import make_tracer

    return make_tracer(no_trace=args.no_trace)


def _production_bundle(reg: LocalRegistry):
    entry = reg.by_label("production")
    if entry is None:
        sys.exit("Chưa có version production. Chạy `python src/run.py init` trước.")
    bundle = load_bundle(config.REPO_ROOT / entry["bundle_path"])
    if bundle.digest != entry["digest"]:
        sys.exit(f"File {entry['bundle_path']} đã bị sửa sau khi đăng ký: digest {bundle.digest} khác "
                 f"{entry['digest']} trong registry. Version là bất biến — hoàn tác thay đổi và tạo bundle mới.")
    return entry, bundle


def _print_gate(g: dict) -> None:
    print(f"\nGATE ({g['policy_version']}): {g['decision']}")
    for c in g.get("checks", []):
        v = c["value"]
        vs = f"{v:.4f}" if isinstance(v, float) else str(v)
        print(f"  [{'OK ' if c['ok'] else 'X  '}] {c['name']:<20} {vs:>10} {c['op']} {c['threshold']}")
    for r in g.get("reasons", []):
        print(f"  - {r}")


def cmd_init(args):
    reg = _registry(args)
    if reg.by_label("production"):
        print(f"Registry đã có production = v{reg.by_label('production')['version']}. Không làm gì.")
        return
    b = load_bundle(config.BUNDLES_DIR / "v1.yaml")
    e = reg.register(b, commit_message="v1 baseline production")
    reg.set_label(e["version"], "production", reason="bootstrap")
    print(f"Đã đăng ký v{e['version']} ({b.digest}) và gắn nhãn production.")


def cmd_status(args):
    reg = _registry(args)
    prod = reg.by_label("production")
    print(f"production -> v{prod['version']} {prod['digest']} ({prod['bundle_path']})" if prod else "Chưa có production")
    for e in reg.state["versions"]:
        mark = " <- production" if prod and e["version"] == prod["version"] else ""
        print(f"  v{e['version']} {e['digest']} {e['model']:<10} {e['bundle_path']} | {e['commit_message']}{mark}")
    if config.AUDIT_PATH.exists():
        lines = config.AUDIT_PATH.read_text(encoding="utf-8").splitlines()[-5:]
        print("\nAudit gần nhất:")
        for ln in lines:
            r = json.loads(ln)
            print(f"  {r['timestamp']} {r['release_id']} {r['decision']:<12} {r['action']:<18} "
                  f"v{r['candidate_version']} -> production v{r['production_version_after']}")


def cmd_eval(args):
    sid = config.student_id()
    reg = _registry(args)
    if args.label:
        entry, bundle = _production_bundle(reg)
        vlabel = f"v{entry['version']}-{bundle.digest[7:15]}"
    else:
        bundle = load_bundle(args.bundle)
        e = reg.find_digest(bundle.digest)
        vlabel = f"v{e['version']}-{bundle.digest[7:15]}" if e else f"cand-{bundle.digest[7:15]}"
    rows, dsv = select_for_student(sid, args.dataset)
    rows = rows[: args.limit] if args.limit else rows
    rep = evaluate(bundle, rows, student_id=sid, dataset_version=dsv, run_label=f"eval-{args.dataset}",
                   version_label=vlabel, judge_timeout=args.judge_timeout, tracer=_tracer(args))
    out = Path(args.out) if args.out else config.REPORTS_DIR / f"eval-{bundle.path.stem}-{bundle.digest[7:15]}.json"
    save_report(rep, out)
    print(f"{bundle.path.name} [{bundle.digest}] dataset {dsv}\n  {format_metrics(rep['metrics'])}\n  report: {out}")
    if not rep["traced"]:
        print("  (không gửi trace lên Langfuse)")


def cmd_gate(args):
    from lab.gate import decide

    base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    cand = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
    g = decide(base["metrics"], cand["metrics"], config.load_policy())
    _print_gate(g)
    if args.out:
        save_report(g, Path(args.out))
    sys.exit(EXIT[g["decision"]])


def cmd_ci(args):
    from lab.gate import decide

    sid = config.student_id()
    reg = LocalRegistry(config.REGISTRY_PATH)
    entry, base = _production_bundle(reg)
    cand = load_bundle(args.candidate)
    rows, dsv = select_for_student(sid)
    rb = evaluate(base, rows, student_id=sid, dataset_version=dsv, run_label="ci-baseline")
    rc = evaluate(cand, rows, student_id=sid, dataset_version=dsv, run_label="ci-candidate")
    print(f"baseline  v{entry['version']} {base.digest}\n  {format_metrics(rb['metrics'])}")
    print(f"candidate {cand.path.name} {cand.digest}\n  {format_metrics(rc['metrics'])}")
    g = decide(rb["metrics"], rc["metrics"], config.load_policy())
    _print_gate(g)
    sys.exit(EXIT[g["decision"]])


def cmd_release(args):
    from lab.release import run_release

    sid = config.student_id()
    override = None
    if args.override:
        override = {"name": args.override, "reason": args.reason or "", "ticket": args.ticket or ""}
    reg = _registry(args)
    rows, dsv = select_for_student(sid)
    res = run_release(candidate=load_bundle(args.candidate), registry=reg, policy=config.load_policy(), tickets=rows,
                      dataset_version=dsv, student_id=sid, reports_dir=config.REPORTS_DIR,
                      audit_path=config.AUDIT_PATH, actor=config.actor(), tracer=_tracer(args), override=override,
                      judge_timeout=args.judge_timeout, limit=args.limit)
    print(f"baseline : {format_metrics(res['baseline']['metrics'])}")
    print(f"candidate: {format_metrics(res['candidate']['metrics'])}")
    _print_gate(res["gate"])
    r = res["record"]
    print(f"\n=> {r['action'].upper()} | release {r['release_id']} | candidate v{r['candidate_version']} | "
          f"production hiện tại: v{r['production_version_after']}")
    print(f"   evidence: {r['evidence']}")


def cmd_make_fault(args):
    from lab.faults import make_fault

    sid = config.student_id()
    entry, prod = _production_bundle(LocalRegistry(config.REGISTRY_PATH))
    data, message = make_fault(prod.data, sid)
    out = config.BUNDLES_DIR / "v3-hotfix.yaml"
    b = save_bundle(data, out)
    print(f"Đã tạo {out.relative_to(config.REPO_ROOT).as_posix()} từ production v{entry['version']}.")
    print(f'Commit message của đồng nghiệp: "{message}"  ->  digest {b.digest}')


def cmd_diff(args):
    a, b = load_bundle(args.a), load_bundle(args.b)
    fields = diff_bundles(a.data, b.data)
    print(f"{a.path.name} {a.digest}  vs  {b.path.name} {b.digest}")
    print(f"Trường pinned khác nhau: {fields or 'không có'}")
    for f in fields:
        if f == "prompt":
            for line in difflib.unified_diff(a.prompt.splitlines(), b.prompt.splitlines(), lineterm="", n=0):
                print("   ", line)
        else:
            print(f"  {f}:\n    - {json.dumps(a.data.get(f), ensure_ascii=False)}\n    + {json.dumps(b.data.get(f), ensure_ascii=False)}")


def cmd_rollback(args):
    from lab.release import rollback

    r = rollback(registry=_registry(args), to_version=args.to_version, audit_path=config.AUDIT_PATH,
                 actor=config.actor(), reason=args.reason, ticket=args.ticket, policy=config.load_policy())
    print(f"Đã rollback: production -> v{r['production_version_after']} (release {r['release_id']})")


def cmd_drift(args):
    from lab.drift import distribution, drift_level, psi

    sid = config.student_id()
    mine, _ = select_for_student(sid, "main")
    peak = load_tickets("peak")
    e, a = distribution(mine), distribution(peak)
    v = psi(e, a)
    print("category      của bạn   cao điểm")
    for k in e:
        print(f"  {k:<12} {e[k]*100:6.1f}%  {a[k]*100:6.1f}%")
    print(f"PSI = {v:.4f} -> {drift_level(v)}")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    config.load_env()
    p = argparse.ArgumentParser(description="Lab Day26 — release gate cho LogiX-VN")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, trace=True):
        sp = sub.add_parser(name)
        sp.set_defaults(fn=fn)
        if trace:
            sp.add_argument("--no-trace", action="store_true", help="Không gửi trace/mirror lên Langfuse")
        return sp

    add("init", cmd_init)
    add("status", cmd_status, trace=False).set_defaults(no_trace=True)
    sp = add("eval", cmd_eval)
    g = sp.add_mutually_exclusive_group(required=True)
    g.add_argument("--bundle")
    g.add_argument("--label", choices=["production"])
    sp.add_argument("--dataset", choices=["main", "peak"], default="main")
    sp.add_argument("--limit", type=int)
    sp.add_argument("--judge-timeout", type=float, default=0.0)
    sp.add_argument("--out")
    sp = add("gate", cmd_gate, trace=False)
    sp.add_argument("--baseline", required=True)
    sp.add_argument("--candidate", required=True)
    sp.add_argument("--out")
    add("ci", cmd_ci, trace=False).add_argument("--candidate", required=True)
    sp = add("release", cmd_release)
    sp.add_argument("--candidate", required=True)
    sp.add_argument("--override")
    sp.add_argument("--reason")
    sp.add_argument("--ticket")
    sp.add_argument("--limit", type=int)
    sp.add_argument("--judge-timeout", type=float, default=0.0)
    add("make-fault", cmd_make_fault, trace=False)
    sp = add("diff", cmd_diff, trace=False)
    sp.add_argument("--a", required=True)
    sp.add_argument("--b", required=True)
    sp = add("rollback", cmd_rollback)
    sp.add_argument("--to-version", type=int, required=True)
    sp.add_argument("--reason", required=True)
    sp.add_argument("--ticket", required=True)
    add("drift", cmd_drift, trace=False)
    args = p.parse_args()
    try:
        args.fn(args)
    except NotImplementedError as exc:
        sys.exit(f"Chưa làm: {exc} — xem CHECKPOINTS.md")
    except (ValueError, KeyError, FileNotFoundError) as exc:
        sys.exit(f"Lỗi: {exc}")


if __name__ == "__main__":
    main()
