"""Currency formatting and procurement financial calculation helpers."""

SUPPORTED_CURRENCIES = ("USD", "INR", "EUR", "GBP", "AED", "SGD")

CURRENCY_SYMBOLS = {
    "USD": "$",
    "INR": "₹",
    "EUR": "€",
    "GBP": "£",
    "AED": "AED ",
    "SGD": "S$",
}


def currency_symbol(code: str | None = "USD") -> str:
    """Return display symbol for an ISO currency code."""
    return CURRENCY_SYMBOLS.get((code or "USD").upper(), f"{(code or 'USD').upper()} ")


def format_currency(amount: float | int | None, currency: str | None = "USD") -> str:
    """Format numeric monetary values cleanly with thousands separators."""
    value = float(amount or 0.0)
    sym = currency_symbol(currency)
    if value < 0:
        return f"-{sym}{abs(value):,.2f}"
    return f"{sym}{value:,.2f}"


def calculate_financial_totals(
    subtotal: float,
    tax_rate: float = 0.0,
    discount_amount: float = 0.0,
    shipping_cost: float = 0.0,
) -> dict[str, float]:
    """Compute tax, discount-adjusted taxable base, and grand total consistently."""
    clean_sub = max(0.0, round(float(subtotal or 0.0), 2))
    clean_rate = max(0.0, float(tax_rate or 0.0))
    clean_disc = max(0.0, min(clean_sub, round(float(discount_amount or 0.0), 2)))
    clean_ship = max(0.0, round(float(shipping_cost or 0.0), 2))

    taxable_amount = max(0.0, clean_sub - clean_disc)
    tax_amount = round(taxable_amount * (clean_rate / 100.0), 2)
    total_amount = round(taxable_amount + tax_amount + clean_ship, 2)
    return {
        "subtotal": clean_sub,
        "tax_rate": round(clean_rate, 2),
        "tax_amount": tax_amount,
        "discount_amount": clean_disc,
        "shipping_cost": clean_ship,
        "total_amount": total_amount,
    }


def normalize_currency_code(code: str | None, default: str = "USD") -> str:
    """Normalize currency input to a supported uppercase 3-letter ISO code."""
    cleaned = (code or default).strip().upper()
    return cleaned if cleaned in CURRENCY_SYMBOLS else default
