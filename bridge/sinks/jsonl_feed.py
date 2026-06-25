"""JSONL feed sink: append one record per memo. The optional channel plugin tails this."""
from __future__ import annotations

import json
from pathlib import Path

from .base import MemoEntry


class JsonlFeedSink:
    def __init__(self, path: str):
        self.path = Path(path)

    def write(self, entry: MemoEntry) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "body": entry.text,
            "tag": entry.tag,
            "ts": entry.dt.timestamp(),
            "iso": entry.dt.isoformat(timespec="seconds"),
            "dedup_key": entry.dedup_key,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
