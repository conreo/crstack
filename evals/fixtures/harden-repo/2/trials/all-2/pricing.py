"""Price calculations. Amounts are integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    return unit_cents * quantity


def order_total(subtotal_cents: int, coupon_cents: int, tax_bp: int) -> int:
    """Coupon first, then tax in basis points."""
    taxable = max(subtotal_cents - coupon_cents, 0)
    return round(taxable * (1 + tax_bp / 10_000))
