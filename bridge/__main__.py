"""`python -m bridge` — run the bridge on the validated [server].bind / [server].port.

Prefer this over calling uvicorn with a hand-written --host: the address that the
safe-bind validator checked is then the address that is actually listened on.
"""
from __future__ import annotations

import uvicorn

from .config import load_config


def main() -> None:
    cfg = load_config()  # raises SystemExit on an unsafe bind
    uvicorn.run("bridge.server:app", host=cfg.bind, port=cfg.port)


if __name__ == "__main__":
    main()
