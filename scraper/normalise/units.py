"""Unit conversion helpers (Rupees, Lakhs, Crores -> Rs in Lakhs)."""

from __future__ import annotations


def rupees_to_lakh(rupees: float | None, decimals: int = 2) -> float | None:
    if rupees is None:
        return None
    return round(rupees / 100_000.0, decimals)


def crore_to_lakh(crores: float | None, decimals: int = 2) -> float | None:
    if crores is None:
        return None
    return round(crores * 100.0, decimals)


def thousands_to_lakh(thousands: float | None, decimals: int = 2) -> float | None:
    if thousands is None:
        return None
    return round(thousands / 100.0, decimals)


def normalise_to_lakh(value: float | None, unit: str = "lakh", decimals: int = 2) -> float | None:
    if value is None:
        return None
    u = unit.strip().lower()
    if u in {"lakh", "lakhs", "lac", "lacs"}:
        return round(value, decimals)
    if u in {"rs", "inr", "rupee", "rupees"}:
        return rupees_to_lakh(value, decimals=decimals)
    if u in {"cr", "crore", "crores"}:
        return crore_to_lakh(value, decimals=decimals)
    if u in {"thousand", "thousands", "k"}:
        return thousands_to_lakh(value, decimals=decimals)
    raise ValueError(f"Unsupported unit: {unit}")
