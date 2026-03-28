"""Normalize address text for accent-insensitive, hyphen-tolerant matching."""

from __future__ import annotations

import re
import unicodedata


def normalize_for_match(s: str) -> str:
    """Lowercase, strip accents, map hyphens/punctuation to spaces, collapse whitespace."""
    if not s or not str(s).strip():
        return ""
    nfd = unicodedata.normalize("NFD", str(s))
    without_marks = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    t = without_marks.lower()
    t = re.sub(r"[,;·]+", " ", t)
    t = t.replace("-", " ").replace("'", " ").replace("`", " ").replace("_", " ")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def compact_alnum(s: str) -> str:
    """Letters and digits only — e.g. 'rose hill' and 'rosehill' align for comparison."""
    return re.sub(r"[^a-z0-9]", "", normalize_for_match(s))
