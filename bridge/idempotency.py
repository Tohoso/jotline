"""Idempotency: dedup memos by (content-hash, minute) in a small JSON state file.

Mirrors the atomic temp-replace + size-cap pattern used by the rally recorder, so
double-taps and client retries within the same minute land exactly once.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

MAX_KEYS = 1000


def make_key(text: str, dt: datetime) -> str:
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return f"{h}:{dt.strftime('%Y-%m-%dT%H:%M')}"


class DedupState:
    def __init__(self, path):
        self.path = Path(path)

    def _load(self) -> dict:
        try:
            if self.path.exists():
                return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            pass
        return {}

    def _save(self, state: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if len(state) > MAX_KEYS:
            for k in list(state.keys())[: len(state) - MAX_KEYS]:
                state.pop(k, None)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(state, ensure_ascii=False, indent=2))
        tmp.replace(self.path)

    def check_and_record(self, key: str, ts_iso: str) -> bool:
        """True if `key` was already seen (duplicate). Else record it and return False."""
        state = self._load()
        if key in state:
            return True
        state[key] = ts_iso
        self._save(state)
        return False
