"""Detect upstream HTML layout drift when expected table labels vanish."""

from __future__ import annotations

from scraper.sources.base import ParsedReport


def collect_drift_warnings(report: ParsedReport, unit_id: str) -> list[str]:
    if not report.missing_expected_labels:
        return []
    joined = ", ".join(report.missing_expected_labels)
    return [f"[{report.scheme}] unit={unit_id} missing expected labels: {joined}"]
