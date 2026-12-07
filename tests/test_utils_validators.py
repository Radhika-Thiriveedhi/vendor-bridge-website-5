"""Unit tests for numeric, date, slug, rating, email, and text validator helpers."""

from datetime import date
from app.utils.validators import (
    clamp_percentage,
    is_valid_email_format,
    parse_date,
    safe_float,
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
