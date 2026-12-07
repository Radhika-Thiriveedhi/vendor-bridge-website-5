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


def test_currency_totals_tax_discount_shipping_edges():
    res = calculate_financial_totals(subtotal=500.0, tax_rate=10.0, discount_amount=100.0, shipping_cost=25.0)
    assert res["tax_amount"] == 40.0
    assert res["total_amount"] == 465.0

    # Discount larger than subtotal clamps cleanly without negative taxable base
    capped = calculate_financial_totals(subtotal=100.0, tax_rate=18.0, discount_amount=250.0, shipping_cost=10.0)
    assert capped["discount_amount"] == 100.0
    assert capped["tax_amount"] == 0.0
    assert capped["total_amount"] == 10.0
