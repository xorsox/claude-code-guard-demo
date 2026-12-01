"""A tiny example module, so the Stop guard has real source to watch."""
from decimal import ROUND_HALF_UP, Decimal


def order_total(prices, tax_rate) -> Decimal:
    """Sum the prices and add tax, in exact decimal money (no floating point)."""
    subtotal = sum((Decimal(str(p)) for p in prices), Decimal("0"))
    total = subtotal * (Decimal("1") + Decimal(str(tax_rate)))
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
