import os
import stat
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bridge.idempotency import DedupState
from bridge.sinks.base import MemoEntry
from bridge.sinks.dailylog import DailyLogSink
from bridge.sinks.jsonl_feed import JsonlFeedSink

JST = timezone(timedelta(hours=9))


def _mode(p):
    return stat.S_IMODE(os.stat(p).st_mode)


def test_data_files_are_owner_only(tmp_path):
    old = os.umask(0o022)
    try:
        dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
        DailyLogSink(str(tmp_path / "dl")).write(MemoEntry(dt=dt, tag="memo", text="x", dedup_key="k"))
        JsonlFeedSink(str(tmp_path / "feed" / "f.jsonl")).write(MemoEntry(dt=dt, tag="memo", text="x", dedup_key="k"))
        DedupState(str(tmp_path / "state" / "s.json")).check_and_record("k", "t")
    finally:
        os.umask(old)
    assert _mode(tmp_path / "dl" / "2026-06-26.md") == 0o600
    assert _mode(tmp_path / "feed" / "f.jsonl") == 0o600
    assert _mode(tmp_path / "state" / "s.json") == 0o600
    for d in ("dl", "feed", "state"):
        assert _mode(tmp_path / d) == 0o700, d
