"""Configurable timezone helpers.

`timezone` in config is an IANA name (e.g. "Asia/Tokyo", "UTC", "America/New_York")
or an explicit fixed offset like "+09:00". Falls back gracefully if the system
lacks the tz database.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

try:  # py3.9+
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None  # type: ignore

# minimal fallback offsets (hours) when tzdata is unavailable
_FALLBACK = {"UTC": 0, "Asia/Tokyo": 9, "America/New_York": -5, "Europe/London": 0}


def resolve_tz(name: str):
    """Resolve an IANA name / fixed offset to a tzinfo. Never raises."""
    if not name or name.upper() == "UTC":
        return timezone.utc
    # explicit fixed offset: +09:00 / -05:00
    if name[0] in "+-" and ":" in name:
        try:
            sign = 1 if name[0] == "+" else -1
            hh, mm = name[1:].split(":")
            return timezone(sign * timedelta(hours=int(hh), minutes=int(mm)))
        except Exception:
            return timezone.utc
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
    if name in _FALLBACK:
        return timezone(timedelta(hours=_FALLBACK[name]))
    return timezone.utc


def now(tz) -> datetime:
    return datetime.now(tz)


def parse_iso(value, tz):
    """Parse an ISO-8601 string into a tz-aware datetime in `tz`. None on failure."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=tz)
        return dt.astimezone(tz)
    except Exception:
        return None
