"""Input parsing and validation helpers."""

from datetime import date, datetime
import re


def safe_float(value, default: float = 0.0, minimum: float | None = None) -> float:
    """Safely coerce numeric inputs to float without raising exceptions."""
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if minimum is not None and parsed < minimum:
        return minimum
    return round(parsed, 2)


def safe_int(value, default: int = 0, minimum: int | None = None) -> int:
    """Safely coerce numeric inputs to int."""
    try:
        parsed = int(float(value))
    except (TypeError, ValueError):
        return default
    if minimum is not None and parsed < minimum:
        return minimum
    return parsed


def parse_date(value: str | date | None, default: date | None = None) -> date | None:
    """Parse ISO YYYY-MM-DD strings into date objects safely."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not value or not isinstance(value, str):
        return default
    cleaned = value.strip()
    if not cleaned:
        return default
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError:
        return default


def slugify_text(text: str) -> str:
    """Generate a URL-friendly slug from text."""
    clean = re.sub(r"[^a-zA-Z0-9\s-]", "", (text or "").strip().lower())
    return re.sub(r"[-\s]+", "-", clean).strip("-") or "item"


def validate_rating_score(value, default: int = 5) -> int:
    """Clamp rating scores strictly within 1..5."""
    score = safe_int(value, default=default)
    return max(1, min(5, score))


def truncate_text(text: str | None, max_len: int = 80) -> str:
    """Truncate long descriptions gracefully for summary tables."""
    if not text:
        return ""
    clean = text.strip()
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 3].rstrip() + "..."


def clamp_percentage(value, default: float = 0.0) -> float:
    """Parse numeric percentage safely and clamp strictly within 0..100."""
    parsed = safe_float(value, default=default, minimum=0.0)
    return min(100.0, parsed)


def is_valid_email_format(email: str | None) -> bool:
    """Perform lightweight syntax check for standard email addresses."""
    if not email or not isinstance(email, str):
        return False
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def sanitize_search_query(value: str | None, max_len: int = 100) -> str:
    """Collapse excessive whitespace and limit query string length."""
    if not value or not isinstance(value, str):
        return ""
    collapsed = re.sub(r"\s+", " ", value).strip()
    return collapsed[:max_len]
