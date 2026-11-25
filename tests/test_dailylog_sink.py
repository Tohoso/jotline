import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bridge.sinks.base import MemoEntry
from bridge.sinks.dailylog import DailyLogSink

JST = timezone(timedelta(hours=9))


def test_format_byte_exact(tmp_path):
    sink = DailyLogSink(str(tmp_path), symlink_name="today.md")
    dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    sink.write(MemoEntry(dt=dt, tag="memo", text="line one\nline two", dedup_key="k"))
    got = (tmp_path / "2026-06-26.md").read_text(encoding="utf-8")
    # byte-compatible with the rally recorder format
    assert got == "- 09:05 [memo] line one\n  │memo│ line two\n"


def test_today_symlink_points_at_current_date(tmp_path):
    sink = DailyLogSink(str(tmp_path), symlink_name="today.md")
    now = datetime.now(JST)
    sink.write(MemoEntry(dt=now, tag="memo", text="x", dedup_key="k"))
    link = tmp_path / "today.md"
    assert link.is_symlink() and os.readlink(link) == now.strftime("%Y-%m-%d") + ".md"


def test_append_order(tmp_path):
    sink = DailyLogSink(str(tmp_path))
    dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    sink.write(MemoEntry(dt=dt, tag="memo", text="a", dedup_key="1"))
    sink.write(MemoEntry(dt=dt, tag="memo", text="b", dedup_key="2"))
    assert (tmp_path / "2026-06-26.md").read_text() == "- 09:05 [memo] a\n- 09:05 [memo] b\n"


def test_custom_tag(tmp_path):
    sink = DailyLogSink(str(tmp_path))
    dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    sink.write(MemoEntry(dt=dt, tag="journal", text="x", dedup_key="1"))
    assert "- 09:05 [journal] x\n" == (tmp_path / "2026-06-26.md").read_text()


def test_backdated_memo_does_not_repoint_today(tmp_path):
    sink = DailyLogSink(str(tmp_path))
    now = datetime.now(JST)
    sink.write(MemoEntry(dt=now, tag="memo", text="today", dedup_key="1"))
    sink.write(MemoEntry(dt=datetime(2001, 1, 1, 9, 0, tzinfo=JST), tag="memo", text="queued", dedup_key="2"))
    sink.write(MemoEntry(dt=datetime(9999, 1, 1, 9, 0, tzinfo=JST), tag="memo", text="future", dedup_key="3"))
    assert os.readlink(tmp_path / "today.md") == now.strftime("%Y-%m-%d") + ".md"
    assert (tmp_path / "2001-01-01.md").exists()
