"""Parse numbers with Indian digit grouping, blanks, NaN, and sentinel tokens."""

from __future__ import annotations

import math
import re

_MISSING_TOKENS = {"", "-", "--", "---", "na", "n/a", "nan", "null", "none", "nil"}


def parse_number(raw: str | int | float | None) -> float | None:
    """Parse an Indian-formatted numeric string into float, or None if missing."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        if isinstance(raw, float) and (math.isnan(raw) or math.isinf(raw)):
            return None
        return float(raw)

    cleaned = raw.replace("\xa0", " ").strip()
    if cleaned.lower() in _MISSING_TOKENS:
        return None

    # Strip commas (works for both 1,23,456.78 and 1,469) and currency symbols
    cleaned = re.sub(r"[₹,\s]", "", cleaned)
    if cleaned.lower() in _MISSING_TOKENS:
        return None

    try:
        val = float(cleaned)
    except ValueError:
        return None
    if math.isnan(val) or math.isinf(val):
        return None
    return val


def parse_int(raw: str | int | float | None) -> int | None:
    num = parse_number(raw)
    if num is None:
        return None
    return int(round(num))


def parse_float(raw: str | int | float | None, decimals: int = 2) -> float | None:
    num = parse_number(raw)
    if num is None:
        return None
    return round(num, decimals)
