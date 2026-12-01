"""Metric quality state evaluation (ok | partial | missing | stale)."""

from __future__ import annotations

from datetime import date

from scraper.config import STALE_THRESHOLD_DAYS
from scraper.models.metrics import MetricValue


def evaluate_metric_state(
    value: int | float | None,
    *,
    as_of: str,
    scheme: str,
    fy: str,
    reference_date: date | None = None,
    is_partial_period: bool = False,
) -> MetricValue:
    if value is None:
        return MetricValue(v=None, state="missing")

    ref = reference_date or date.today()
    as_of_date = date.fromisoformat(as_of)

    # Active FY 2026-27 VB-G RAM G period: check staleness against reference date
    if fy == "2026-27" and scheme == "VBGRAMG":
        age_days = (ref - as_of_date).days
        if age_days > STALE_THRESHOLD_DAYS:
            return MetricValue(v=value, state="stale")
        if is_partial_period:
            return MetricValue(v=value, state="partial")

    if is_partial_period:
        return MetricValue(v=value, state="partial")

    return MetricValue(v=value, state="ok")
