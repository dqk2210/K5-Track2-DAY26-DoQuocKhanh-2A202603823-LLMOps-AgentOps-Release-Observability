"""Chạy một bundle trên bộ ticket và tính metric (offline suite, slide §3). File này đã hoàn chỉnh."""

import json
import math
import random
import uuid
from datetime import datetime, timezone

from .mock_llm import simulate
from .tracing import Tracer

FIELDS = ("category", "priority", "escalate")
METRIC_KEYS = ("n", "scored", "judge_coverage", "json_valid_rate", "category_acc", "priority_acc", "escalate_acc",
               "score", "tool_error_rate", "p95_latency_ms", "cost_per_item_usd")


def _p95(values):
    if not values:
        return None
    s = sorted(values)
    return s[max(0, math.ceil(0.95 * len(s)) - 1)]


def _judge(result: dict, gold: dict):
    if not result["json_valid"]:
        return {f: False for f in FIELDS}
    return {f: result["parsed"].get(f) == gold[f] for f in FIELDS}


def evaluate(bundle, tickets: list[dict], *, student_id: str, dataset_version: str, run_label: str,
             version_label: str = "candidate", judge_timeout: float = 0.0, tracer: Tracer | None = None) -> dict:
    """Chạy bundle trên `tickets`, trả về report (dict) gồm metric tổng và chi tiết từng ticket.

    judge_timeout: tỉ lệ ticket giả lập "judge chưa chấm xong" (0.0–1.0) để thấy tình huống thiếu bằng chứng.
    """
    tracer = tracer or Tracer()
    run_id = f"{run_label}-{uuid.uuid4().hex[:8]}"
    run_meta = {"run_id": run_id, "run_label": run_label, "student_id": student_id, "dataset_version": dataset_version}
    items = []
    for t in tickets:
        r = simulate(bundle, t)
        judged = random.Random(f"{t['id']}:judge").random() >= judge_timeout
        correct = _judge(r, t["gold"]) if judged else None
        trace_id = tracer.trace_item(bundle=bundle, version_label=version_label, ticket=t, result=r,
                                     correct=correct, run_meta=run_meta)
        items.append({
            "ticket_id": t["id"], "json_valid": r["json_valid"], "finish_reason": r["finish_reason"],
            "tool_error": r["tool_error"], "needs_lookup": t["needs_lookup"], "correct": correct,
            "latency_ms": r["latency_ms"], "cost_usd": r["cost_usd"], "output": r["output_text"], "trace_id": trace_id,
        })
    tracer.flush()

    n = len(items)
    scored = [i for i in items if i["correct"] is not None]
    lookups = [i for i in items if i["needs_lookup"]]
    acc = {f: (sum(i["correct"][f] for i in scored) / len(scored)) if scored else None for f in FIELDS}
    metrics = {
        "n": n,
        "scored": len(scored),
        "judge_coverage": len(scored) / n if n else 0.0,
        "json_valid_rate": sum(i["json_valid"] for i in items) / n if n else None,
        "category_acc": acc["category"],
        "priority_acc": acc["priority"],
        "escalate_acc": acc["escalate"],
        "score": (sum(acc.values()) / len(FIELDS)) if scored else None,
        "tool_error_rate": (sum(i["tool_error"] for i in lookups) / len(lookups)) if lookups else 0.0,
        "p95_latency_ms": _p95([i["latency_ms"] for i in items]),
        "cost_per_item_usd": (sum(i["cost_usd"] for i in items) / n) if n else None,
    }
    metrics = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in metrics.items()}
    return {
        "run_id": run_id,
        "run_label": run_label,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "student_id": student_id,
        "bundle": {"name": bundle.name, "path": bundle.path.as_posix(), "digest": bundle.digest,
                   "model": bundle.model, "version_label": version_label},
        "dataset": {"version": dataset_version, "n": n, "judge_timeout": judge_timeout},
        "traced": tracer.enabled,
        "metrics": metrics,
        "items": items,
    }


def save_report(report: dict, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def format_metrics(m: dict) -> str:
    def pct(x):
        return "—" if x is None else f"{x * 100:.1f}%"
    return (f"n={m['n']} (chấm {m['scored']}, coverage {pct(m['judge_coverage'])}) | score {pct(m['score'])} "
            f"[cat {pct(m['category_acc'])}, pri {pct(m['priority_acc'])}, esc {pct(m['escalate_acc'])}] | "
            f"json_valid {pct(m['json_valid_rate'])} | tool_err {pct(m['tool_error_rate'])} | "
            f"p95 {m['p95_latency_ms']:.0f} ms | cost/item ${m['cost_per_item_usd']:.6f}")
