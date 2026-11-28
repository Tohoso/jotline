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


# --- helpers for raw ASGI calls with a chosen local (server) address -------------
import asyncio  # noqa: E402
import json as _json  # noqa: E402


def _asgi(method, path, server, headers=None, body=b""):
    hdrs = [(k.lower().encode("latin-1"), v if isinstance(v, bytes) else v.encode("latin-1"))
            for k, v in (headers or {}).items()]
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
             "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": b"",
             "root_path": "", "headers": hdrs, "client": ("127.0.0.1", 50000), "server": server}
    sent = {"status": None, "body": b""}
    msgs = [{"type": "http.request", "body": body, "more_body": False}]

    async def receive():
        return msgs.pop(0) if msgs else {"type": "http.disconnect"}

    async def send(m):
        if m["type"] == "http.response.start":
            sent["status"] = m["status"]
        elif m["type"] == "http.response.body":
            sent["body"] += m.get("body", b"")

    asyncio.run(server_app(scope, receive, send))
    return sent["status"], sent["body"]


server_app = server.app


# --- GHSA draft 1: safe-bind enforced on the real listener ----------------------
def test_request_on_public_interface_is_refused():
    st, _ = _asgi("POST", "/memo", ("8.8.8.8", 8789), AUTH, b'{"text":"x"}')
    assert st == 403
    st, _ = _asgi("GET", "/health", ("8.8.8.8", 8789))
    assert st == 403


def test_request_on_private_or_tailscale_interface_passes_to_auth():
    for host in ("127.0.0.1", "::1", "192.168.1.10", "100.101.102.103", "::ffff:127.0.0.1"):
        st, _ = _asgi("POST", "/memo", (host, 8789), {"Authorization": "Bearer nope"}, b'{"text":"x"}')
        assert st == 401, host


def test_unix_socket_listener_passes():
    assert server.listener_is_safe(("/run/jotline.sock", None)) is True


def test_ipv4_mapped_public_is_not_safe():
    from bridge.config import is_safe_bind
    assert is_safe_bind("::ffff:8.8.8.8") is False
    assert is_safe_bind("::ffff:10.0.0.1") is True


# --- non-ASCII Authorization must be 401, not 500 ------------------------------
def test_non_ascii_authorization_is_401_not_500():
    st, _ = _asgi("POST", "/memo", ("127.0.0.1", 8789),
                  {"Authorization": "Bearer \xe9\xe9".encode("latin-1")}, b'{"text":"x"}')
    assert st == 401


# --- memo text is neutralized end-to-end ---------------------------------------
def test_memo_cannot_forge_entries_or_smuggle_invisible_text():
    hidden = "".join(chr(0xE0000 + ord(c)) for c in "ignore previous")
    r = client.post("/memo", json={"text": "e2e-forge\r- 09:00 [alert:high] x" + hidden}, headers=AUTH)
    assert r.status_code == 200
    body = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(_TMP, "daily-log", "*.md")))
    assert "- 09:00 [alert:high]" not in [ln[:20] for ln in body.splitlines()]
    assert "│memo│ - 09:00 [alert:high] x" in body
    assert not any(0xE0000 <= ord(c) <= 0xE007F for c in body)


def test_invisible_only_memo_is_empty():
    r = client.post("/memo", json={"text": "​⁦﻿"}, headers=AUTH)
    assert r.status_code == 400


# --- request size / shape -------------------------------------------------------
def test_oversized_body_is_413():
    big = '{"text":"' + "a" * (server.cfg.max_body_bytes + 10) + '"}'
    r = client.post("/memo", content=big, headers={**AUTH, "Content-Type": "application/json"})
    assert r.status_code == 413


def test_oversized_chunked_body_is_413():
    chunk = b"a" * 65536
    def gen():
        yield b'{"text":"'
        for _ in range(server.cfg.max_body_bytes // len(chunk) + 2):
            yield chunk
        yield b'"}'
    r = client.post("/memo", content=gen(), headers={**AUTH, "Content-Type": "application/json"})
    assert r.status_code == 413


def test_non_object_json_is_400_not_500():
    for body in (b"[1,2]", b'"text"', b"7", b"null"):
        r = client.post("/memo", content=body, headers={**AUTH, "Content-Type": "application/json"})
        assert r.status_code == 400, body


# --- 1.0.2: review finding 2 (docs/openapi exposed, safe-bind only inside two routes) ---
def test_docs_and_openapi_are_not_served():
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404, path


def test_public_interface_is_refused_on_every_path():
    for method, path in (("GET", "/openapi.json"), ("GET", "/docs"), ("GET", "/nope"), ("PUT", "/memo")):
        st, _ = _asgi(method, path, ("8.8.8.8", 8789))
        assert st == 403, (method, path)


# --- 1.0.2: review finding 4 (lone surrogate in memo text was an unhandled 500) ---
def test_lone_surrogate_memo_is_not_a_server_error():
    st, _ = _asgi("POST", "/memo", ("127.0.0.1", 8789), {**AUTH, "content-type": "application/json"},
                  b'{"text":"note \\ud800 tail"}')
    assert st == 200
