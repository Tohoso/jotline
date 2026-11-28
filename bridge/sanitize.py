"""Neutralize memo text before it is redacted, written, or forwarded.

1. Every Unicode line boundary (CR, CRLF, VT, FF, FS/GS/RS, NEL, U+2028, U+2029)
   becomes "\\n". Sinks only prefix continuation lines after "\\n", so any other
   boundary let a memo start a new top-level `- HH:MM [any-tag] ...` entry when the
   log is read with universal newlines / str.splitlines() — forging provenance.
2. Invisible format/control characters are dropped: zero-width spaces/joiners
   used for steganography, bidi overrides, and Unicode TAG characters
   (U+E0000-U+E007F, "ASCII smuggling"). The operator cannot see them in the share
   sheet, but a model reads them, so they would let text copied from a web page or
   message carry hidden instructions into the agent's trusted context.
   Kept: "\\n", "\\t", and U+200D ZERO WIDTH JOINER (needed for emoji sequences).
3. (1.0.2) Surrogates, private-use and unassigned code points (categories Cs, Co, Cn)
   are dropped too, as are code points that render as blank space but are letters
   or symbols (U+034F, U+115F, U+1160, U+3164, U+FFA0, U+2800). Variation selectors
   (U+FE00-U+FE0F, U+E0100-U+E01EF) carry no visible glyph of their own, so a run of
   them could smuggle arbitrary bytes; one is kept only right after an emoji, a
   keycap base or a CJK ideograph, and never two in a row.
"""
from __future__ import annotations

import unicodedata

_KEEP = {"\n", "\t", "‍"}
_DROP_CATEGORIES = ("Cf", "Cc", "Cs", "Co", "Cn")
_BLANK_LOOKALIKES = {"\u034f", "\u115f", "\u1160", "\u3164", "\uffa0", "\u2800"}


def _is_variation_selector(ch: str) -> bool:
    o = ord(ch)
    return 0xFE00 <= o <= 0xFE0F or 0xE0100 <= o <= 0xE01EF


def _is_vs_base(ch: str) -> bool:
    o = ord(ch)
    if ch in "0123456789#*" or ch in "\u00a9\u00ae\u203c\u2049\u2122\u2139\u3030\u303d\u3297\u3299":
        return True
    if 0x2190 <= o <= 0x21FF or 0x2300 <= o <= 0x23FF or 0x25A0 <= o <= 0x27BF or 0x2900 <= o <= 0x297F:
        return True
    if 0x2B00 <= o <= 0x2BFF or 0x1F000 <= o <= 0x1FAFF:
        return True
    return (0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF
            or 0x20000 <= o <= 0x3FFFF)


def neutralize(text: str) -> str:
    if not text:
        return text
    text = "\n".join(text.splitlines())
    out: list[str] = []
    for ch in text:
        if _is_variation_selector(ch):
            if out and _is_vs_base(out[-1]):
                out.append(ch)
            continue
        if ch in _KEEP:
            out.append(ch)
            continue
        if ch in _BLANK_LOOKALIKES or unicodedata.category(ch) in _DROP_CATEGORIES:
            continue
        out.append(ch)
    return "".join(out)
