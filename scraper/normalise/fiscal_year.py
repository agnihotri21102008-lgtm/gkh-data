"""Financial year (April-March) and Indian DD-MM-YYYY date parsing."""

from __future__ import annotations

from datetime import date
import re

_FY_RE = re.compile(r"(\d{4})\s*[-–/]\s*(\d{2,4})")
_DATE_DMY_RE = re.compile(r"(\d{2})[-/](\d{2})[-/](\d{4})")
_DATE_ISO_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def normalise_fy(raw: str) -> str:
    """Normalise 'FY 2026-2027' or '2026-27' into '2026-27'."""
    m = _FY_RE.search(raw)
    if not m:
        raise ValueError(f"Unrecognised financial year: {raw!r}")
    start_year = int(m.group(1))
    end_part = m.group(2)
    end_two = end_part[-2:] if len(end_part) == 4 else end_part
    return f"{start_year}-{end_two}"


def fy_bounds(fy: str) -> tuple[str, str]:
    """Return (from_iso, to_iso) for an Indian April-March financial year."""
    norm = normalise_fy(fy)
    start_year = int(norm[:4])
    return f"{start_year}-04-01", f"{start_year + 1}-03-31"


def parse_indian_date(raw: str) -> str:
    """Parse '01-12-2026' or '2026-12-01' into ISO YYYY-MM-DD."""
    s = raw.strip()
    m_iso = _DATE_ISO_RE.search(s)
    if m_iso:
        return f"{m_iso.group(1)}-{m_iso.group(2)}-{m_iso.group(3)}"
    m_dmy = _DATE_DMY_RE.search(s)
    if m_dmy:
        day, month, year = int(m_dmy.group(1)), int(m_dmy.group(2)), int(m_dmy.group(3))
        date(year, month, day)  # validate calendar date
        return f"{year:04d}-{month:02d}-{day:02d}"
    raise ValueError(f"Unrecognised date format: {raw!r}")
