"""Test công khai: chạy `pytest -q` từ thư mục gốc repo. Coach còn một bộ test ẩn kiểm tra kỹ hơn."""

import json
import re

import pytest

from lab.bundle import compute_digest
from lab.gate import QUALITY_CHECKS, decide

BUNDLE = {"name": "x", "model": "logix-mini", "params": {"temperature": 0.2, "max_tokens": 256},
          "prompt": "Trả về JSON", "tools": [{"name": "lookup_order", "parameters": {"order_id": "string"}}]}


# ---------- CP2: digest ----------
def test_digest_format():
    assert re.fullmatch(r"sha256:[0-9a-f]{16}", compute_digest(BUNDLE))


def test_digest_changes_when_temperature_changes():
    other = json.loads(json.dumps(BUNDLE))
    other["params"]["temperature"] = 0.3
    assert compute_digest(other) != compute_digest(BUNDLE)


def test_digest_ignores_description():
    assert compute_digest({**BUNDLE, "description": "mô tả khác"}) == compute_digest(BUNDLE)


# ---------- CP3: gate ----------
def test_gate_pass(policy, metrics):
    g = decide(metrics(), metrics(score=0.85), policy)
    assert g["decision"] == "PASS"
    assert [c["name"] for c in g["checks"]] == list(QUALITY_CHECKS)


def test_gate_fail_on_tool_errors(policy, metrics):
    g = decide(metrics(), metrics(tool_error_rate=0.25), policy)
    assert g["decision"] == "FAIL"
    assert any(not c["ok"] and c["name"] == "tool_error_rate" for c in g["checks"])


def test_gate_inconclusive_when_too_few_samples(policy, metrics):
    g = decide(metrics(), metrics(n=5), policy)
    assert g["decision"] == "INCONCLUSIVE"
    assert g["reasons"]


# ---------- CP4: release ----------
class FakeRegistry:
    def __init__(self):
        self.labels = {"production": 1}
        self.versions = {1: {"version": 1, "digest": "sha256:aaaa"}}

    def register(self, bundle):
        for e in self.versions.values():
            if e["digest"] == bundle.digest:
                return e
        v = max(self.versions) + 1
        self.versions[v] = {"version": v, "digest": bundle.digest}
        return self.versions[v]

    def set_label(self, version, label="production", reason=""):
        self.labels[label] = version
        return self.versions[version]

    def by_label(self, label="production"):
        return self.versions[self.labels[label]]


class FakeBundle:
    digest = "sha256:bbbb"
    data = {}
    path = None


def _run(tmp_path, policy, decision, override=None):
    from lab.release import decide_and_record

    reg = FakeRegistry()
    rec = decide_and_record(release_id="rel-test", gate_result={"decision": decision}, candidate=FakeBundle(),
                            baseline_entry=reg.by_label(), registry=reg, audit_path=tmp_path / "audit.jsonl",
                            policy=policy, dataset_version="ds-x", evidence={}, actor="tester", override=override)
    return reg, rec


def test_release_pass_promotes(tmp_path, policy):
    reg, rec = _run(tmp_path, policy, "PASS")
    assert rec["action"] == "promoted" and reg.labels["production"] == 2


def test_release_fail_blocks(tmp_path, policy):
    reg, rec = _run(tmp_path, policy, "FAIL")
    assert rec["action"] == "blocked" and reg.labels["production"] == 1
    assert (tmp_path / "audit.jsonl").read_text(encoding="utf-8").count("\n") == 1


def test_release_override_requires_ticket(tmp_path, policy):
    with pytest.raises(ValueError):
        _run(tmp_path, policy, "FAIL", override={"name": "emergency-promotion-v1", "reason": "gấp", "ticket": ""})
