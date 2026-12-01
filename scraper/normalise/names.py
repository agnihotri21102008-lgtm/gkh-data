"""Name cleaning, Devanagari detection, and LGD matching normalisation."""

from __future__ import annotations

import re
import unicodedata

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_NOISE_WORDS_RE = re.compile(r"\b(gram\s+panchayat|panchayat|gp|block|rural|urban)\b")


def is_devanagari(text: str) -> bool:
    return bool(text and _DEVANAGARI_RE.search(text))


def clean_display_name(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(text.replace("\xa0", " ").split()).strip()


def normalise_for_match(text: str | None, strip_suffixes: bool = False) -> str:
    if not text:
        return ""
    norm = unicodedata.normalize("NFKC", text).lower().strip()
    if is_devanagari(norm):
        return re.sub(r"\s+", " ", norm)
    norm = _NON_ALNUM_RE.sub(" ", norm)
    if strip_suffixes:
        norm = _NOISE_WORDS_RE.sub(" ", norm)
    return re.sub(r"\s+", " ", norm).strip()
