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


_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "w", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "d", "ढ़": "dh", "फ़": "f",
}
_VOWELS = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
}
_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "n", "ँ": "n", "ः": "h", "्": "",
}


def devanagari_to_latin(text: str) -> str:
    """Phonetic Devanagari-to-Latin transliteration for LGD fuzzy matching."""
    out: list[str] = []
    chars = [ch for ch in unicodedata.normalize("NFKC", text) if ch not in ("\u200d", "\u200c", "़")]
    i = 0
    while i < len(chars):
        ch = chars[i]
        if ch in _CONSONANTS:
            out.append(_CONSONANTS[ch])
            nxt = chars[i + 1] if i + 1 < len(chars) else ""
            if nxt not in _MATRAS and nxt not in (" ", "-", "") and nxt in _CONSONANTS:
                out.append("a")
        elif ch in _VOWELS:
            out.append(_VOWELS[ch])
        elif ch in _MATRAS:
            out.append(_MATRAS[ch])
        elif ch.isalnum() or ch.isspace():
            out.append(ch.lower())
        else:
            out.append(" ")
        i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


def phonetic_key(text: str) -> str:
    """Collapse Indian English/Hindi spelling variants (ee/i, oo/u, v/w, shree/sri)."""
    s = devanagari_to_latin(text) if is_devanagari(text) else normalise_for_match(text, strip_suffixes=True)
    s = s.replace("shree", "sri").replace("shri", "sri")
    s = s.replace("ee", "i").replace("oo", "u").replace("aa", "a")
    s = s.replace("v", "w").replace("ph", "f").replace("bh", "b").replace("dh", "d")
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"\s+", "", s)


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
