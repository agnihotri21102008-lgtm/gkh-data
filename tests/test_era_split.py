from scraper.normalise.era_split import period_for_source
from scraper.normalise.fiscal_year import normalise_fy, parse_indian_date


def test_normalise_fy_and_date():
    assert normalise_fy("FY 2026-2027") == "2026-27"
    assert normalise_fy("2021-22") == "2021-22"
    assert parse_indian_date("01-12-2026") == "2026-12-01"


def test_era_split_transition_year():
    pre = period_for_source("2026-27", "MGNREGA", "2026-12-01")
    assert pre.scheme == "MGNREGA"
    assert pre.date_from == "2026-04-01"
    assert pre.date_to == "2026-06-30"
    assert pre.guaranteed_days == 100

    post = period_for_source("2026-27", "VBGRAMG", "2026-12-01")
    assert post.scheme == "VBGRAMG"
    assert post.date_from == "2026-07-01"
    assert post.date_to == "2026-12-01"
    assert post.guaranteed_days == 125

    hist = period_for_source("2025-26", "MGNREGA", "2026-12-01")
    assert hist.date_from == "2025-04-01"
    assert hist.date_to == "2026-03-31"
    assert hist.guaranteed_days == 100
