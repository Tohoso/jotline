"""JSONL feed sink: append one record per memo. The optional channel plugin tails this."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .base import MemoEntry


class JsonlFeedSink:
    def __init__(self, path: str):
        self.path = Path(path)

    def write(self, entry: MemoEntry) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        rec = {
            "body": entry.text,
            "tag": entry.tag,
            "ts": entry.dt.timestamp(),
            "iso": entry.dt.isoformat(timespec="seconds"),
            "dedup_key": entry.dedup_key,
        }
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
