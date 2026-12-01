"""Scheme era splitting across the 1 July 2026 MGNREGA -> VB-G RAM G transition."""

from __future__ import annotations

from dataclasses import dataclass

from scraper.config import ERA_TRANSITION_DATE
from scraper.normalise.fiscal_year import fy_bounds


@dataclass(frozen=True)
class PeriodSpec:
    scheme: str  # "MGNREGA" | "VBGRAMG"
    date_from: str
    date_to: str
    guaranteed_days: int


def period_for_source(fy: str, scheme: str, as_of: str) -> PeriodSpec:
    """Compute canonical date range and guaranteed days for a scheme period in a FY."""
    fy_start, fy_end = fy_bounds(fy)
    if scheme == "MGNREGA":
        if fy == "2026-27":
            return PeriodSpec(
                scheme="MGNREGA",
                date_from="2026-04-01",
                date_to="2026-06-30",
                guaranteed_days=100,
            )
        return PeriodSpec(
            scheme="MGNREGA",
            date_from=fy_start,
            date_to=min(fy_end, as_of) if as_of < fy_end and as_of >= fy_start else fy_end,
            guaranteed_days=100,
        )
    if scheme == "VBGRAMG":
        date_from = ERA_TRANSITION_DATE if fy == "2026-27" else fy_start
        date_to = min(fy_end, as_of) if as_of >= date_from else date_from
        return PeriodSpec(
            scheme="VBGRAMG",
            date_from=date_from,
            date_to=date_to,
            guaranteed_days=125,
        )
    raise ValueError(f"Unknown scheme: {scheme!r}")
