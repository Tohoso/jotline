"""jotline configuration: TOML file + env-var overrides, with safe-bind validation.

Load order: defaults -> config.toml (or $JOTLINE_CONFIG) -> JOTLINE_* env overrides.
Refuses to start on an unsafe (public / 0.0.0.0) bind unless allow_public_bind is set.
"""
from __future__ import annotations

import ipaddress
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    bind: str = "127.0.0.1"
    port: int = 8789
    token_file: str = "./jotline.token"
    state_file: str = "./state/memo-state.json"
    max_body_bytes: int = 262144       # reject larger request bodies with 413
    timezone: str = "Asia/Tokyo"
    tag: str = "memo"
    max_len: int = 1200
    redact: str = "secrets"            # off | secrets | strict
    redact_module: str = "bridge.redact"
    sinks_enabled: list = field(default_factory=lambda: ["dailylog"])
    dailylog_dir: str = "./daily-log"
    dailylog_date_format: str = "%Y-%m-%d"
    dailylog_symlink_name: str = "today.md"
    feed_path: str = "./feed/memo-feed.jsonl"
    webhook_url: str = ""
    webhook_header: str = ""
    allow_public_bind: bool = False


def is_safe_bind(addr: str) -> bool:
    """Loopback / RFC1918 private / link-local / Tailscale CGNAT (100.64/10) only.
    Rejects 0.0.0.0 and public addresses."""
    if addr == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    if getattr(ip, "ipv4_mapped", None):  # ::ffff:a.b.c.d -> judge the IPv4 address
        ip = ip.ipv4_mapped
    if ip.is_unspecified:  # 0.0.0.0 / ::
        return False
    if ip.is_loopback or ip.is_private or ip.is_link_local:
        return True
    return ip in ipaddress.ip_network("100.64.0.0/10")


def _truthy(v: str) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def _env(cfg: Config) -> None:
    g = os.environ.get
    cfg.bind = g("JOTLINE_SERVER_BIND", cfg.bind)
    cfg.port = int(g("JOTLINE_SERVER_PORT", cfg.port))
    cfg.token_file = g("JOTLINE_SERVER_TOKEN_FILE", cfg.token_file)
    cfg.state_file = g("JOTLINE_SERVER_STATE_FILE", cfg.state_file)
    cfg.max_body_bytes = int(g("JOTLINE_SERVER_MAX_BODY_BYTES", cfg.max_body_bytes))
    cfg.timezone = g("JOTLINE_MEMO_TIMEZONE", cfg.timezone)
    cfg.tag = g("JOTLINE_MEMO_TAG", cfg.tag)
    cfg.max_len = int(g("JOTLINE_MEMO_MAX_LEN", cfg.max_len))
    cfg.redact = g("JOTLINE_MEMO_REDACT", cfg.redact)
    cfg.redact_module = g("JOTLINE_MEMO_REDACT_MODULE", cfg.redact_module)
    if g("JOTLINE_SINKS_ENABLED"):
        cfg.sinks_enabled = [s.strip() for s in g("JOTLINE_SINKS_ENABLED").split(",") if s.strip()]
    cfg.dailylog_dir = g("JOTLINE_DAILYLOG_DIR", cfg.dailylog_dir)
    cfg.dailylog_date_format = g("JOTLINE_DAILYLOG_DATE_FORMAT", cfg.dailylog_date_format)
    cfg.dailylog_symlink_name = g("JOTLINE_DAILYLOG_SYMLINK_NAME", cfg.dailylog_symlink_name)
    cfg.feed_path = g("JOTLINE_FEED_PATH", cfg.feed_path)
    cfg.webhook_url = g("JOTLINE_WEBHOOK_URL", cfg.webhook_url)
    cfg.webhook_header = g("JOTLINE_WEBHOOK_HEADER", cfg.webhook_header)
    if g("JOTLINE_ALLOW_PUBLIC_BIND"):
        cfg.allow_public_bind = _truthy(g("JOTLINE_ALLOW_PUBLIC_BIND"))


def load_config(path: str | None = None) -> Config:
    cfg = Config()
    p = Path(path or os.environ.get("JOTLINE_CONFIG", "./config.toml"))
    data: dict = {}
    if p.exists():
        with p.open("rb") as f:
            data = tomllib.load(f)
    server = data.get("server", {}) or {}
    memo = data.get("memo", {}) or {}
    sinks = data.get("sinks", {}) or {}
    dl = sinks.get("dailylog", {}) or {}
    feed = sinks.get("jsonl_feed", {}) or {}
    wh = sinks.get("webhook", {}) or {}

    cfg.bind = server.get("bind", cfg.bind)
    cfg.port = int(server.get("port", cfg.port))
    cfg.token_file = server.get("token_file", cfg.token_file)
    cfg.state_file = server.get("state_file", cfg.state_file)
    cfg.max_body_bytes = int(server.get("max_body_bytes", cfg.max_body_bytes))
    cfg.timezone = memo.get("timezone", cfg.timezone)
    cfg.tag = memo.get("tag", cfg.tag)
    cfg.max_len = int(memo.get("max_len", cfg.max_len))
    cfg.redact = memo.get("redact", cfg.redact)
    cfg.redact_module = memo.get("redact_module", cfg.redact_module)
    if isinstance(sinks.get("enabled"), list):
        cfg.sinks_enabled = list(sinks["enabled"])
    cfg.dailylog_dir = dl.get("dir", cfg.dailylog_dir)
    cfg.dailylog_date_format = dl.get("date_format", cfg.dailylog_date_format)
    cfg.dailylog_symlink_name = dl.get("symlink_name", cfg.dailylog_symlink_name)
    cfg.feed_path = feed.get("path", cfg.feed_path)
    cfg.webhook_url = wh.get("url", cfg.webhook_url)
    cfg.webhook_header = wh.get("header", cfg.webhook_header)

    _env(cfg)

    if not cfg.allow_public_bind and not is_safe_bind(cfg.bind):
        raise SystemExit(
            f"jotline: refusing unsafe bind '{cfg.bind}'. Bind to a loopback / private / "
            f"Tailscale (100.64/10) address. To override (NOT recommended), set "
            f"JOTLINE_ALLOW_PUBLIC_BIND=1 or run install.sh --i-understand-this-is-public."
        )
    return cfg
