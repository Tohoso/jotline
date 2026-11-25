"""Generic, locale-agnostic redactor.

Masks high-confidence secrets from a memo BEFORE it is written or forwarded.
This is a deliberately conservative DEFAULT — a deployment can point
`[memo].redact_module` at its own module exposing `redact(text, profile)` to add
locale/business rules (e.g. non-Latin keyword lists). No locale wordlists ship here.

profiles:
  off      no-op
  secrets  (default) API/cloud tokens, credit-card-like digit runs, keyword-adjacent OTPs
  strict   secrets + phone numbers + email addresses
"""
from __future__ import annotations

import re

_API = re.compile(
    r"(?:sk-(?:ant|proj|svcacct|admin)-[A-Za-z0-9_\-]{20,}"   # Anthropic / OpenAI project & service keys
    r"|sk-[A-Za-z0-9]{16,}"
    r"|(?<![A-Za-z0-9])[sr]k_(?:live|test)_[A-Za-z0-9]{16,}"  # Stripe secret / restricted
    r"|gh[pousr]_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|glpat-[A-Za-z0-9_\-]{20,}"
    r"|(?:AKIA|ASIA)[0-9A-Z]{12,}"
    r"|xox[abposre]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_\-]{30,}"
    r"|ya29\.[0-9A-Za-z_\-]{20,}"                             # Google OAuth access token
    r"|hf_[A-Za-z0-9]{30,}"                                   # Hugging Face
    r"|(?<![A-Za-z0-9_\-])eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"  # JWT
    r"|Bearer\s+[A-Za-z0-9._\-]{16,})"
)
# PEM private key block; an unterminated block is masked to the end of the text
_PEM = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)", re.S)
# 13-16 digit runs (space/hyphen separated) — gated on actual digit count
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){13,16}(?!\d)")
# OTP only when a strong keyword sits nearby (avoids masking ordinary numbers)
_OTP_KW = re.compile(
    r"(otp|passcode|verif|one[ -]?time|2fa|two[ -]?factor|auth(?:entication)?\s*code|security\s*code)",
    re.I,
)
_PHONE = re.compile(r"(?<![\w.])\+?\d[\d \-().]{7,}\d(?![\w])")
# start only at the beginning of a local-part run: with \b every "a.a.a..." boundary
# was a new start that rescanned the rest of the text (quadratic, ~1 s at 32 KiB)
_EMAIL = re.compile(r"(?<![A-Za-z0-9._%+\-])[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")


def _digits(s: str) -> int:
    return sum(c.isdigit() for c in s)


def _otp(s: str, window: int = 25) -> str:
    out: list[str] = []
    last = 0
    for m in re.finditer(r"\d{4,8}", s):
        i, j = m.start(), m.end()
        if _OTP_KW.search(s[max(0, i - window): j + window]):
            out.append(s[last:i])
            out.append("[OTP]")
            last = j
    out.append(s[last:])
    return "".join(out)


def redact(text, profile: str = "secrets"):
    """Mask sensitive values. Empty/None passes through unchanged."""
    if not text or profile == "off":
        return text
    s = _PEM.sub("[SECRET]", text)
    s = _API.sub("[SECRET]", s)
    s = _CARD.sub(lambda m: "[CARD]" if _digits(m.group()) >= 13 else m.group(), s)
    s = _otp(s)
    if profile == "strict":
        s = _PHONE.sub("[PHONE]", s)
        s = _EMAIL.sub("[EMAIL]", s)
    return s


if __name__ == "__main__":
    cases = [
        ("token sk-abcd1234efgh5678ijkl", "secrets", "[SECRET]", "sk-abcd"),
        ("export GH=ghp_ABCDEFGHIJ1234567890XY", "secrets", "[SECRET]", "ghp_ABCDEF"),
        ("card 4111 1111 1111 1111", "secrets", "[CARD]", "4111"),
        ("your otp is 482913", "secrets", "[OTP]", "482913"),
        ("the 2026 budget plan", "secrets", "2026", "[OTP]"),
        ("call +1 415 555 0132", "strict", "[PHONE]", "555"),
        ("call +1 415 555 0132", "secrets", "415", "[PHONE]"),
        ("mail me at a@example.com", "strict", "[EMAIL]", "example.com"),
        ("just a normal note", "secrets", "normal note", "["),
        ("", "secrets", "", "x"),
        (None, "secrets", None, "x"),
    ]
    ok = 0
    for i, (inp, prof, must, mustnot) in enumerate(cases):
        got = redact(inp, profile=prof)
        cin = (must in ("", None)) or (must in (got or ""))
        cout = (mustnot == "x") or (mustnot not in (got or ""))
        if cin and cout:
            ok += 1
        else:
            print(f"FAIL[{i}] in={inp!r} prof={prof} -> {got!r}")
    print(f"redact self-test: {ok}/{len(cases)} passed")
    raise SystemExit(0 if ok == len(cases) else 1)
