"""Đọc ticket và chọn bộ ticket riêng của từng học viên. File này đã hoàn chỉnh."""

import hashlib
import json
import random

from .config import DATA_DIR

DATASETS = {"main": "tickets.jsonl", "peak": "tickets_peak.jsonl"}
SUBSET_SIZE = 20
MIN_LOOKUP_ITEMS = 4


def load_tickets(name: str = "main") -> list[dict]:
    with open(DATA_DIR / DATASETS[name], encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def dataset_version(rows: list[dict]) -> str:
    ids = ",".join(r["id"] for r in rows)
    return "ds-" + hashlib.sha256(ids.encode()).hexdigest()[:10]


def select_for_student(student_id: str, name: str = "main", size: int = SUBSET_SIZE) -> tuple[list[dict], str]:
    """Mỗi học viên nhận một bộ `size` ticket cố định, chọn theo mã học viên.

    Bộ ticket luôn có ít nhất MIN_LOOKUP_ITEMS ticket cần tra cứu đơn hàng (dùng tool).
    """
    pool = load_tickets(name)
    size = min(size, len(pool))
    salt = 0
    while True:
        rng = random.Random(f"logix-{name}-{student_id}-{salt}")
        rows = sorted(rng.sample(pool, size), key=lambda r: r["id"])
        if sum(r["needs_lookup"] for r in rows) >= min(MIN_LOOKUP_ITEMS, size):
            return rows, dataset_version(rows)
        salt += 1
