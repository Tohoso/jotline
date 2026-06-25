"""Sink registry / factory."""
from __future__ import annotations

from .base import MemoEntry, Sink
from .dailylog import DailyLogSink
from .jsonl_feed import JsonlFeedSink
from .webhook import WebhookSink

__all__ = ["MemoEntry", "Sink", "build_sinks"]


def build_sinks(cfg) -> list:
    sinks: list = []
    for name in cfg.sinks_enabled:
        if name == "dailylog":
            sinks.append(DailyLogSink(cfg.dailylog_dir, cfg.dailylog_date_format, cfg.dailylog_symlink_name))
        elif name == "jsonl_feed":
            sinks.append(JsonlFeedSink(cfg.feed_path))
        elif name == "webhook":
            sinks.append(WebhookSink(cfg.webhook_url, cfg.webhook_header))
        else:
            raise ValueError(f"unknown sink: {name!r} (valid: dailylog, jsonl_feed, webhook)")
    return sinks
