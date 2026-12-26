from types import SimpleNamespace

import pytest

from restaurant_scraper.parsing import listing_id, parse_review_count, update_present


@pytest.mark.parametrize("text,expected", [
    ("(1,234 reviews)", 1234),
    ("1.234 recensioni", 1234),
    ("1\u00a0234 recensioni", 1234),
    ("12,345,678", 12345678),
    ("87 reviews", 87),
    ("no reviews", None),
    (None, None),
])
def test_review_count(text, expected):
    assert parse_review_count(text) == expected


def test_listing_id():
    assert listing_id("https://www.tripadvisor.com/Restaurant_Review-g187888-d123-Reviews-X.html") == "123"
    assert listing_id("https://example.org/") is None
    assert listing_id(None) is None


def test_missing_values_do_not_overwrite():
    record = SimpleNamespace(rating_avg=4.5, address="Via Etna 1", phone="095")
    update_present(record, {"rating_avg": None, "address": "  ", "phone": "096"},
                   ("rating_avg", "address", "phone", "website"))
    assert record == SimpleNamespace(rating_avg=4.5, address="Via Etna 1", phone="096")


def test_zero_is_a_value():
    record = SimpleNamespace(total_reviews=5)
    update_present(record, {"total_reviews": 0}, ("total_reviews",))
    assert record.total_reviews == 0
