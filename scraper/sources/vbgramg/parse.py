"""Parse VB-G RAM G panchayat report HTML into canonical metrics."""

from __future__ import annotations

from scraper.sources.base import ParsedReport, parse_at_a_glance_table

VBGRAMG_LABEL_MAP: dict[str, tuple[str, str]] = {
    "Total No. of JobCards issued": ("jobCardHouseholds", "int"),
    "Total No. of Active Workers": ("activeWorkers", "int"),
    "Persondays of Central Liability so far": ("persondays", "int"),
    "Average days of employment provided per Household": ("avgDaysPerHousehold", "float"),
    "Total No. of HHs Completed 125 Days of Wage Employment": ("householdsCompletedGuarantee", "int"),
    "Total Households Worked": ("householdsWorked", "int"),
    "Total Exp(Rs. in Lakhs.)": ("expenditureLakh", "float"),
    "Wages including (skilled/Semiskilled)(Rs. In Lakhs)": ("wageExpLakh", "float"),
    "Material(Rs. In Lakhs)": ("materialExpLakh", "float"),
    "% payments gererated within 15 days": ("paymentsOnTimePct", "float"),
}

VBGRAMG_REQUIRED_LABELS = (
    "Total No. of JobCards issued",
    "Total No. of Active Workers",
    "Persondays of Central Liability so far",
    "Total Households Worked",
    "Total Exp(Rs. in Lakhs.)",
    "% payments gererated within 15 days",
)


def parse_vbgramg_html(html: str) -> ParsedReport:
    return parse_at_a_glance_table(
        html,
        scheme="VBGRAMG",
        label_to_metric=VBGRAMG_LABEL_MAP,
        required_labels=VBGRAMG_REQUIRED_LABELS,
    )
