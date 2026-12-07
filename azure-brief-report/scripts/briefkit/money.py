"""Currency-aware amount formatting. Totals are summed as floats; only rounding and display use Decimal."""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal

ZERO_DECIMAL_CURRENCIES = {"JPY", "KRW", "VND", "CLP", "ISK", "UGX", "XAF", "XOF"}
SYMBOLS = {"JPY": "¥", "USD": "$", "EUR": "€", "GBP": "£"}


def format_amount(value: float, currency: str) -> str:
    digits = 0 if currency in ZERO_DECIMAL_CURRENCIES else 2
    exponent = Decimal(1) if digits == 0 else Decimal("0.01")
    rounded = Decimal(str(value)).quantize(exponent, rounding=ROUND_HALF_EVEN)
    prefix = SYMBOLS.get(currency, f"{currency} ")
    return f"{prefix}{rounded:,.{digits}f}"
