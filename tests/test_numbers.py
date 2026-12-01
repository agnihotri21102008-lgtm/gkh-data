from scraper.normalise.numbers import parse_float, parse_int, parse_number


def test_indian_digit_grouping():
    assert parse_int("1,469") == 1469
    assert parse_int("1,23,456") == 123456
    assert parse_float("12,34,567.89") == 1234567.89
    assert parse_float("₹ 2.11") == 2.11


def test_missing_tokens():
    for tok in ("", " ", "-", "--", "NaN", "N/A", "null", None):
        assert parse_number(tok) is None
        assert parse_int(tok) is None
        assert parse_float(tok) is None
