"""Đường dẫn, biến môi trường và mã học viên. File này đã hoàn chỉnh, không cần sửa."""

import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
RELEASE_DIR = REPO_ROOT / "release"
BUNDLES_DIR = RELEASE_DIR / "bundles"
POLICY_PATH = RELEASE_DIR / "policy.yaml"
REGISTRY_PATH = RELEASE_DIR / "registry.json"
AUDIT_PATH = RELEASE_DIR / "audit_log.jsonl"
REPORTS_DIR = REPO_ROOT / "submission" / "reports"
STUDENT_FILE = REPO_ROOT / "student.yaml"


def load_env() -> None:
    load_dotenv(REPO_ROOT / ".env")


def student_id() -> str:
    """Mã học viên: ưu tiên biến môi trường LAB_STUDENT_ID, sau đó `student.yaml`."""
    sid = os.environ.get("LAB_STUDENT_ID", "").strip()
    if not sid and STUDENT_FILE.exists():
        sid = str((yaml.safe_load(STUDENT_FILE.read_text(encoding="utf-8")) or {}).get("student_id") or "").strip()
    if not sid or sid in {"MSSV", "<MSSV>", "0"}:
        sys.exit("Chưa khai báo mã học viên: điền `student_id` trong student.yaml (xem CHECKPOINTS.md, CP0).")
    return sid


def load_policy(path: Path = POLICY_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def actor() -> str:
    return os.environ.get("LAB_ACTOR") or os.environ.get("GITHUB_ACTOR") or f"student-{student_id()}"
