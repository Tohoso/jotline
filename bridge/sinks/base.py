"""Sink interface."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class MemoEntry:
    dt: datetime      # tz-aware, in the configured timezone
    tag: str
    text: str         # already length-capped + redacted + rstripped
    dedup_key: str


class Sink(Protocol):
    def write(self, entry: MemoEntry) -> None: ...
