"""Registry: version bất biến + nhãn (alias) di động `production` (slide §2). File này đã hoàn chỉnh.

Nguồn sự thật là file `release/registry.json` trong repo (commit được, người chấm đọc được).
Nếu có key Langfuse, mỗi version được mirror sang Langfuse Prompt Management và nhãn được dời theo,
để bạn thấy cùng lịch sử version/nhãn trên giao diện Langfuse.
"""

import json
import os
import warnings
from datetime import datetime, timezone
from pathlib import Path

LANGFUSE_PROMPT_NAME = "logix-ops-triage"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _rel(path: Path) -> str:
    from .config import REPO_ROOT

    try:
        return Path(path).resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return Path(path).as_posix()


class LocalRegistry:
    def __init__(self, path: Path, mirror_langfuse: bool = False):
        self.path = Path(path)
        self.state = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else \
            {"name": LANGFUSE_PROMPT_NAME, "versions": [], "labels": {}, "label_history": []}
        self._lf = _langfuse_client() if mirror_langfuse else None

    # ---- đọc ----
    def entry(self, version: int) -> dict:
        for e in self.state["versions"]:
            if e["version"] == version:
                return e
        raise KeyError(f"Không có version {version} trong registry")

    def by_label(self, label: str = "production") -> dict | None:
        v = self.state["labels"].get(label)
        return self.entry(v) if v is not None else None

    def find_digest(self, digest: str) -> dict | None:
        return next((e for e in self.state["versions"] if e["digest"] == digest), None)

    # ---- ghi ----
    def register(self, bundle, commit_message: str = "") -> dict:
        """Đăng ký bundle thành version mới (bất biến). Cùng digest -> trả về version đã có."""
        existing = self.find_digest(bundle.digest)
        if existing:
            return existing
        entry = {
            "version": len(self.state["versions"]) + 1,
            "digest": bundle.digest,
            "bundle_path": _rel(bundle.path),
            "model": bundle.model,
            "commit_message": commit_message or bundle.data.get("commit_message", ""),
            "created_at": _now(),
            "langfuse_version": None,
        }
        entry["langfuse_version"] = self._mirror_create(bundle, entry)
        self.state["versions"].append(entry)
        self._save()
        return entry

    def set_label(self, version: int, label: str = "production", reason: str = "") -> dict:
        """Dời nhãn sang `version`. Nhãn là duy nhất: mỗi nhãn chỉ trỏ tới một version."""
        entry = self.entry(version)
        previous = self.state["labels"].get(label)
        self.state["labels"][label] = version
        self.state["label_history"].append(
            {"label": label, "from": previous, "to": version, "at": _now(), "reason": reason})
        self._mirror_label(entry, label)
        self._save()
        return entry

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- mirror Langfuse (best effort) ----
    def _mirror_create(self, bundle, entry):
        if not self._lf:
            return None
        try:
            config = {k: bundle.data[k] for k in ("model", "params", "tools") if k in bundle.data}
            config["digest"] = bundle.digest
            p = self._lf.create_prompt(name=LANGFUSE_PROMPT_NAME, prompt=bundle.prompt, config=config, labels=[],
                                       commit_message=f"v{entry['version']} {entry['commit_message']}"[:200])
            return p.version
        except Exception as exc:
            print(f"[registry] Không mirror được sang Langfuse: {exc}")
            return None

    def _mirror_label(self, entry, label):
        if not self._lf or not entry.get("langfuse_version"):
            return
        try:
            self._lf.update_prompt(name=LANGFUSE_PROMPT_NAME, version=entry["langfuse_version"], new_labels=[label])
        except Exception as exc:
            print(f"[registry] Không dời được nhãn trên Langfuse: {exc}")


def _langfuse_client():
    if any(os.environ.get(k, "").strip() in {"", "pk-lf-...", "sk-lf-..."} for k in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")):
        return None
    try:
        from langfuse import get_client

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return get_client()
    except Exception:
        return None
