"""Webhook sink: best-effort POST of the memo to a downstream URL (stdlib only)."""
from __future__ import annotations

import json
import urllib.request

from .base import MemoEntry


class WebhookSink:
    def __init__(self, url: str, header: str = ""):
        self.url = url
        self.header = header

    def write(self, entry: MemoEntry) -> None:
        if not self.url:
            return
        body = json.dumps(
            {"text": entry.text, "tag": entry.tag, "ts": entry.dt.isoformat(timespec="seconds")}
        ).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        if self.header and ":" in self.header:
            k, v = self.header.split(":", 1)
            req.add_header(k.strip(), v.strip())
        urllib.request.urlopen(req, timeout=5).read()
