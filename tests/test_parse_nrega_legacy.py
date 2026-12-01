from pathlib import Path
from scraper.sources.nrega_legacy.parse import parse_nrega_legacy_html

FIXTURE = Path(__file__).parent / "fixtures" / "nrega_legacy" / "panchayat_report.sample.html"


def test_parse_nrega_legacy_fixture():
    html = FIXTURE.read_text(encoding="utf-8")
    rep = parse_nrega_legacy_html(html)

    assert rep.scheme == "MGNREGA"
    assert rep.as_of == "2026-12-01"
    assert rep.missing_expected_labels == []
    assert set(["2026-27", "2025-26", "2024-25", "2023-24", "2022-23", "2021-22"]).issubset(
        rep.fy_metrics.keys()
    )

    m26 = rep.fy_metrics["2026-27"]
    assert m26["persondays"] == 2580
    assert m26["householdsWorked"] == 133
    assert m26["expenditureLakh"] == 9.59
    assert m26["wageExpLakh"] == 4.65
    assert m26["materialExpLakh"] == 4.94

    m25 = rep.fy_metrics["2025-26"]
    assert m25["persondays"] == 18490
    assert m25["householdsCompletedGuarantee"] == 15
    assert m25["expenditureLakh"] == 53.35
