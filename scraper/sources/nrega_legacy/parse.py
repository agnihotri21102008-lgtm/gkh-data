"""Parse legacy MGNREGA panchayat report HTML into multi-year canonical metrics."""

from __future__ import annotations

from scraper.sources.base import ParsedReport, parse_at_a_glance_table

NREGA_LABEL_MAP: dict[str, tuple[str, str]] = {
    "Total No. of JobCards issued": ("jobCardHouseholds", "int"),
    "Total No. of Active Workers": ("activeWorkers", "int"),
    "Persondays of Central Liability so far": ("persondays", "int"),
    "Average days of employment provided per Household": ("avgDaysPerHousehold", "float"),
    "Total No of HHs completed 100 Days of Wage Employment": ("householdsCompletedGuarantee", "int"),
    "Total Households Worked": ("householdsWorked", "int"),
    "Total Exp(Rs. in Lakhs.)": ("expenditureLakh", "float"),
    "Wages(Rs. In Lakhs)": ("wageExpLakh", "float"),
    "Material and skilled Wages(Rs. In Lakhs)": ("materialExpLakh", "float"),
    "% payments gererated within 15 days": ("paymentsOnTimePct", "float"),
}

NREGA_REQUIRED_LABELS = (
    "Total No. of JobCards issued",
    "Total No. of Active Workers",
    "Persondays of Central Liability so far",
    "Total Households Worked",
    "Total Exp(Rs. in Lakhs.)",
    "% payments gererated within 15 days",
)


def parse_nrega_legacy_html(html: str) -> ParsedReport:
    return parse_at_a_glance_table(
        html,
        scheme="MGNREGA",
        label_to_metric=NREGA_LABEL_MAP,
        required_labels=NREGA_REQUIRED_LABELS,
    )
