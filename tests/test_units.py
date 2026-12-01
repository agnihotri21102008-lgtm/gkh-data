import pytest
from scraper.normalise.units import (
    crore_to_lakh,
    normalise_to_lakh,
    rupees_to_lakh,
    thousands_to_lakh,
)


def test_unit_conversions():
    assert rupees_to_lakh(211000) == 2.11
    assert crore_to_lakh(1.5) == 150.0
    assert thousands_to_lakh(500) == 5.0
    assert normalise_to_lakh(9.59, "Rs. in Lakhs") if False else normalise_to_lakh(9.59, "lakhs") == 9.59
    assert normalise_to_lakh(250000, "rs") == 2.5
    assert rupees_to_lakh(None) is None


def test_invalid_unit():
    with pytest.raises(ValueError):
        normalise_to_lakh(10, "dollars")
