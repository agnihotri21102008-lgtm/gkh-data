from pathlib import Path
from scraper.sources.vbgramg.parse import parse_vbgramg_html

FIXTURE = Path(__file__).parent / "fixtures" / "vbgramg" / "panchayat_report.sample.html"


def test_parse_vbgramg_fixture():
    html = FIXTURE.read_text(encoding="utf-8")
    rep = parse_vbgramg_html(html)

    assert rep.scheme == "VBGRAMG"
    assert rep.as_of == "2026-12-01"
    assert rep.missing_expected_labels == []
    assert "2026-27" in rep.fy_metrics

    m = rep.fy_metrics["2026-27"]
    assert m["jobCardHouseholds"] == 1469
    assert m["activeWorkers"] == 642
    assert m["persondays"] == 872
    assert m["householdsWorked"] == 49
    assert m["avgDaysPerHousehold"] == 17.8
    assert m["householdsCompletedGuarantee"] == 0
    assert m["expenditureLakh"] == 2.11
    assert m["wageExpLakh"] == 2.11
    assert m["materialExpLakh"] == 0.0
    assert m["paymentsOnTimePct"] == 100.0
