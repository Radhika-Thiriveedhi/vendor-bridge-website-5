"""Unit tests for numeric, date, slug, rating, email, and text validator helpers."""

from datetime import date
from app.utils.validators import (
    clamp_percentage,
    is_valid_email_format,
    parse_date,
    safe_float,
    sanitize_search_query,
    safe_int,
    slugify_text,
    truncate_text,
    validate_rating_score,
)


def test_percentage_clamp_and_email_syntax():
    assert clamp_percentage("145.5") == 100.0
    assert clamp_percentage("-10") == 0.0
    assert clamp_percentage("bad", default=12.5) == 12.5
    assert is_valid_email_format("buyer@alpha.com") is True
    assert is_valid_email_format("not-an-email") is False
    assert is_valid_email_format(None) is False


def test_validators_numeric_and_date_bounds():
    assert safe_float("19.999", minimum=0.0) == 20.0
    assert safe_float("-5", minimum=1.0) == 1.0
    assert safe_float("abc", default=3.5) == 3.5
    assert safe_int("42.9") == 42
    assert safe_int("bad", default=7) == 7
    assert parse_date("2026-12-07") == date(2026, 12, 7)
    assert parse_date(date(2026, 1, 15)) == date(2026, 1, 15)
    assert parse_date("bad-date", default=date(2026, 1, 1)) == date(2026, 1, 1)
    assert parse_date("") is None


def test_validators_slug_rating_truncate_and_search():
    assert slugify_text("Steel Bolts & Nuts!") == "steel-bolts-nuts"
    assert slugify_text("   ") == "item"
    assert validate_rating_score(99) == 5
    assert validate_rating_score(-3) == 1
    assert validate_rating_score("bad", default=4) == 4
    assert truncate_text("Short", 20) == "Short"
    assert truncate_text("A" * 30, 10) == "AAAAAAA..."
    assert sanitize_search_query("  brass   valves  ") == "brass valves"
    assert sanitize_search_query(None) == ""


def test_file_handler_extensions_and_allowlist(app):
    from app.utils.file_handler import allowed_file, get_file_extension

    assert get_file_extension("INVOICE.PDF") == "pdf"
    assert get_file_extension("README") == ""
    with app.app_context():
        assert allowed_file("Compliance.PDF") is True
        assert allowed_file("script.sh") is False
        assert allowed_file("noext") is False
