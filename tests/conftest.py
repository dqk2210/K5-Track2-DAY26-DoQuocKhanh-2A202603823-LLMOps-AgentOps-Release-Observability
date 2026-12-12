import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture
def policy():
    return yaml.safe_load((ROOT / "release" / "policy.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def metrics():
    """Tạo dict metric hợp lệ; truyền keyword để ghi đè từng giá trị."""
    def make(**kw):
        m = {"n": 20, "scored": 20, "judge_coverage": 1.0, "json_valid_rate": 1.0, "category_acc": 0.9,
             "priority_acc": 0.8, "escalate_acc": 0.8, "score": 0.8, "tool_error_rate": 0.0,
             "p95_latency_ms": 1000.0, "cost_per_item_usd": 0.0001}
        m.update(kw)
        return m
    return make
