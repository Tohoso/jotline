"""jotline bridge — FastAPI receiver.

    GET  /health  -> liveness
    POST /memo    -> append a one-tap shared memo to the configured sinks

Auth: Bearer token from `[server].token_file` (constant-time compare, fail-closed).
Run: python -m bridge   (listens on [server].bind / [server].port from the config)
(use deploy/install.sh to generate config + token and print the exact command).

Safe-bind is enforced per request on the socket's real local address, so running
`uvicorn bridge.server:app --host 0.0.0.0` directly cannot bypass the validator.
Since 1.0.2 the check is an HTTP middleware (every path and method), and the
FastAPI docs/openapi endpoints are disabled.
"""
from __future__ import annotations

import hmac
import importlib
import json
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request

from .config import is_safe_bind, load_config
from .idempotency import DedupState, make_key
from .sanitize import neutralize
from .sinks import MemoEntry, build_sinks
from .timestamp import now as tz_now
from .timestamp import parse_iso, resolve_tz

cfg = load_config()
TZ = resolve_tz(cfg.timezone)
SINKS = build_sinks(cfg)
DEDUP = DedupState(cfg.state_file)


def _load_redactor():
    if cfg.redact == "off":
        return lambda text, profile="off": text
    try:
        mod = importlib.import_module(cfg.redact_module)
        return mod.redact
    except Exception as e:  # fall back to the bundled generic redactor
        sys.stderr.write(f"jotline: redact_module {cfg.redact_module!r} unavailable ({e}); using bundled redactor\n")
        from . import redact as _r
        return _r.redact


REDACT = _load_redactor()


def _token() -> str:
    try:
        return Path(cfg.token_file).read_text().strip()
    except Exception:
        return ""


def _truncate(s: str, limit: int) -> str:
    return s[: limit - 1] + "…" if len(s) > limit else s


def listener_is_safe(server) -> bool:
    """`server` is the ASGI scope's (local_host, local_port) for this connection.

    uvicorn fills it from getsockname() of the accepted socket, so for a 0.0.0.0
    listener it is the concrete interface the client reached. Requests that arrive on
    a public interface are refused unless allow_public_bind is set. Unix sockets
    (port None) and non-IP test transports are not network listeners and pass."""
    if cfg.allow_public_bind or not server:
        return True
    host, port = server[0], (server[1] if len(server) > 1 else None)
    if port is None:
        return True
    try:
        import ipaddress
        ipaddress.ip_address(str(host).split("%", 1)[0])
    except ValueError:
        return True
    return is_safe_bind(str(host).split("%", 1)[0])


def _require_safe_listener(request: Request) -> None:
    if not listener_is_safe(request.scope.get("server")):
        raise HTTPException(status_code=403, detail="refused: request arrived on a non-private interface")


# 1.0.2: no interactive docs or schema (they were served on every interface without auth),
# and the safe-bind check runs for every request (404/405 included), not only inside routes.
app = FastAPI(title="jotline", docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def _refuse_public_interface(request: Request, call_next):
    if not listener_is_safe(request.scope.get("server")):
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail": "refused: request arrived on a non-private interface"}, status_code=403)
    return await call_next(request)


@app.get("/health")
def health(request: Request):
    _require_safe_listener(request)
    return {"ok": True, "ts": tz_now(TZ).isoformat(timespec="seconds")}


@app.post("/memo")
async def memo(request: Request):
    _require_safe_listener(request)
    want = _token()
    got = request.headers.get("authorization", "")
    # compare bytes: hmac.compare_digest raises TypeError on non-ASCII str, which
    # turned a junk header into an unauthenticated 500 with a traceback in the log
    got_b = got.encode("latin-1", "replace")
    want_b = f"Bearer {want}".encode("utf-8")
    if not want or not hmac.compare_digest(got_b, want_b):
        raise HTTPException(status_code=401, detail="unauthorized")

    limit = cfg.max_body_bytes
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise HTTPException(status_code=413, detail="body too large")
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise HTTPException(status_code=413, detail="body too large")
    try:
        payload = json.loads(bytes(body))
    except Exception:
        raise HTTPException(status_code=400, detail="invalid json")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="json body must be an object")

    raw = payload.get("text") or ""
    if not neutralize(str(raw)).strip():
        raise HTTPException(status_code=400, detail="empty text")

    # Client `ts` is advisory (lets an offline-queued memo land on its real day);
    # otherwise stamp server-side. Either way the time is rendered in the configured tz.
    dt = parse_iso(payload.get("ts"), TZ) or tz_now(TZ)

    safe = REDACT(neutralize(str(raw)), profile=cfg.redact)
    safe = _truncate(safe, cfg.max_len).rstrip()

    key = make_key(safe, dt)
    if DEDUP.check_and_record(key, dt.isoformat(timespec="seconds")):
        return {"ok": True, "dedup": True}

    entry = MemoEntry(dt=dt, tag=cfg.tag, text=safe, dedup_key=key)
    results: dict = {}
    for s in SINKS:
        name = type(s).__name__
        try:
            s.write(entry)
            results[name] = "ok"
        except Exception as e:
            results[name] = f"error: {e}"
            sys.stderr.write(f"jotline sink {name} failed: {e}\n")

    if results and all(v.startswith("error") for v in results.values()):
        raise HTTPException(status_code=500, detail="all sinks failed")
    return {"ok": True, "sinks": results}
