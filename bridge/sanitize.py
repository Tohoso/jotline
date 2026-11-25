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
"""
from __future__ import annotations

import unicodedata

_KEEP = {"\n", "\t", "‍"}


def neutralize(text: str) -> str:
    if not text:
        return text
    text = "\n".join(text.splitlines())
    return "".join(ch for ch in text if ch in _KEEP or unicodedata.category(ch) not in ("Cf", "Cc"))
