"""End-to-end test of the bridge via FastAPI TestClient (no phone, no network).

Env is set BEFORE importing bridge.server because config loads at import time.
"""
import glob
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

_TMP = tempfile.mkdtemp(prefix="jotline-e2e-")
_TOKEN = "test-token-abc123"
with open(os.path.join(_TMP, "jotline.token"), "w") as _f:
    _f.write(_TOKEN + "\n")

os.environ.update({
    "JOTLINE_CONFIG": os.path.join(_TMP, "no-such-config.toml"),
    "JOTLINE_SERVER_BIND": "127.0.0.1",
    "JOTLINE_SERVER_TOKEN_FILE": os.path.join(_TMP, "jotline.token"),
    "JOTLINE_SERVER_STATE_FILE": os.path.join(_TMP, "state.json"),
    "JOTLINE_DAILYLOG_DIR": os.path.join(_TMP, "daily-log"),
    "JOTLINE_SINKS_ENABLED": "dailylog",
    "JOTLINE_MEMO_TAG": "memo",
    "JOTLINE_MEMO_TIMEZONE": "Asia/Tokyo",
})

from fastapi.testclient import TestClient  # noqa: E402

from bridge import server  # noqa: E402

client = TestClient(server.app)
AUTH = {"Authorization": f"Bearer {_TOKEN}"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_rejects_missing_and_wrong_token():
    assert client.post("/memo", json={"text": "x"}).status_code == 401
    assert client.post("/memo", json={"text": "x"}, headers={"Authorization": "Bearer nope"}).status_code == 401


def test_rejects_empty_text():
    assert client.post("/memo", json={"text": "   "}, headers=AUTH).status_code == 400


def test_memo_lands_in_daily_log():
    r = client.post("/memo", json={"text": "a hidden premise"}, headers=AUTH)
    assert r.status_code == 200 and r.json()["ok"] is True
    files = glob.glob(os.path.join(_TMP, "daily-log", "*.md"))
    assert files, "daily-log file not created"
    assert "[memo] a hidden premise" in open(files[0], encoding="utf-8").read()


def test_dedup_same_minute():
    client.post("/memo", json={"text": "dup line zzz"}, headers=AUTH)
    r2 = client.post("/memo", json={"text": "dup line zzz"}, headers=AUTH)
    assert r2.json().get("dedup") is True
