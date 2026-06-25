import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bridge.idempotency import DedupState, make_key

JST = timezone(timedelta(hours=9))


def test_same_text_same_minute_is_dup(tmp_path):
    st = DedupState(str(tmp_path / "state.json"))
    dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    k = make_key("hello", dt)
    assert st.check_and_record(k, dt.isoformat()) is False
    assert st.check_and_record(k, dt.isoformat()) is True


def test_different_minute_not_dup(tmp_path):
    st = DedupState(str(tmp_path / "state.json"))
    d1 = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    d2 = datetime(2026, 6, 26, 9, 6, tzinfo=JST)
    assert st.check_and_record(make_key("x", d1), "a") is False
    assert st.check_and_record(make_key("x", d2), "b") is False


def test_different_text_not_dup(tmp_path):
    st = DedupState(str(tmp_path / "state.json"))
    dt = datetime(2026, 6, 26, 9, 5, tzinfo=JST)
    assert st.check_and_record(make_key("a", dt), "t") is False
    assert st.check_and_record(make_key("b", dt), "t") is False
