"""Daily-log sink: append a memo to <dir>/<YYYY-MM-DD>.md as a timeline entry.

Line format is intentionally byte-compatible with the rally recorder so memos sit
naturally beside other daily-log entries:
    - HH:MM [tag] first line
      │tag│ continuation line
A `today.md` symlink (configurable name) always points at the current dated file.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from .base import MemoEntry


class DailyLogSink:
    def __init__(self, dir: str, date_format: str = "%Y-%m-%d", symlink_name: str = "today.md"):
        self.dir = Path(dir)
        self.date_format = date_format
        self.symlink_name = symlink_name

    def _format(self, entry: MemoEntry) -> str:
        hhmm = entry.dt.strftime("%H:%M")
        # splitlines(): any line boundary (not only "\n") becomes a prefixed continuation
        lines = entry.text.splitlines() or [""]
        out = [f"- {hhmm} [{entry.tag}] {lines[0]}"]
        for ln in lines[1:]:
            out.append(f"  │{entry.tag}│ {ln}")
        return "\n".join(out)

    def write(self, entry: MemoEntry) -> None:
        self.dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        date_key = entry.dt.strftime(self.date_format)
        memfile = self.dir / f"{date_key}.md"
        # new files are owner-only: memos are private thoughts, not world-readable logs
        fd = os.open(memfile, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(self._format(entry) + "\n")
        # only the file for the server's current date may become today.md: a memo
        # carrying an old/future client `ts` must not repoint the agent's "today"
        if date_key == datetime.now(entry.dt.tzinfo).strftime(self.date_format):
            self._update_symlink(memfile.name)

    def _update_symlink(self, target_name: str) -> None:
        if not self.symlink_name:
            return
        link = self.dir / self.symlink_name
        try:
            tmp = self.dir / (self.symlink_name + ".tmp")
            if tmp.is_symlink() or tmp.exists():
                tmp.unlink()
            os.symlink(target_name, tmp)  # relative target within dir
            os.replace(tmp, link)
        except Exception:
            pass
