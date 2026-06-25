"""jotline bridge — FastAPI receiver.

    GET  /health  -> liveness
    POST /memo    -> append a one-tap shared memo to the configured sinks

Auth: Bearer token from `[server].token_file` (constant-time compare, fail-closed).
Run: uvicorn bridge.server:app --host <bind> --port <port>
(use deploy/install.sh to generate config + token and print the exact command).
"""
from __future__ import annotations

import hmac
import importlib
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request

from .config import load_config
from .idempotency import DedupState, make_key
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


app = FastAPI(title="jotline")


@app.get("/health")
def health():
    return {"ok": True, "ts": tz_now(TZ).isoformat(timespec="seconds")}


@app.post("/memo")
async def memo(request: Request):
    want = _token()
    got = request.headers.get("authorization", "")
    if not want or not hmac.compare_digest(got, f"Bearer {want}"):
        raise HTTPException(status_code=401, detail="unauthorized")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="invalid json")

    raw = (payload or {}).get("text") or ""
    if not str(raw).strip():
        raise HTTPException(status_code=400, detail="empty text")

    # Client `ts` is advisory (lets an offline-queued memo land on its real day);
    # otherwise stamp server-side. Either way the time is rendered in the configured tz.
    dt = parse_iso((payload or {}).get("ts"), TZ) or tz_now(TZ)

    safe = REDACT(str(raw), profile=cfg.redact)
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
