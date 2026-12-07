"""Unit tests for VendorBridge currency symbols, formatting, and procurement totals."""

from app.utils.currency import (
    SUPPORTED_CURRENCIES,
    calculate_financial_totals,
    currency_symbol,
    format_currency,
    normalize_currency_code,
)


def test_supported_currencies_and_formatting():
    assert "USD" in SUPPORTED_CURRENCIES and "INR" in SUPPORTED_CURRENCIES
    assert normalize_currency_code(" inr ") == "INR"
    assert normalize_currency_code("XYZ") == "USD"
    assert currency_symbol("EUR") == "€"
    assert currency_symbol("JPY") == "JPY "
    assert format_currency(1250.5, "USD") == "$1,250.50"
    assert format_currency(-40, "GBP") == "-£40.00"
