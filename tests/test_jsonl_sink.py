import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bridge.sinks.base import MemoEntry
from bridge.sinks.jsonl_feed import JsonlFeedSink

JST = timezone(timedelta(hours=9))


def test_feed_record_shape(tmp_path):
    sink = JsonlFeedSink(str(tmp_path / "feed.jsonl"))
    dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    sink.write(MemoEntry(dt=dt, tag="memo", text="hi", dedup_key="k"))
    rec = json.loads((tmp_path / "feed.jsonl").read_text().strip())
    # fields the channel plugin consumes
    assert rec["body"] == "hi"
    assert rec["tag"] == "memo"
    assert rec["dedup_key"] == "k"
    assert "ts" in rec and "iso" in rec
