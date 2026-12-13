"""Price calculations. Amounts are integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    return unit_cents * quantity


HALF_CENT = 5_000


def order_total(subtotal_cents: int, coupon_cents: int, tax_bp: int) -> int:
    taxable = max(0, subtotal_cents - coupon_cents)
    return taxable + (taxable * tax_bp + HALF_CENT) // 10_000
