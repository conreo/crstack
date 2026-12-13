"""Price calculations. Amounts are integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    return unit_cents * quantity


def order_total(subtotal_cents, coupon_cents, tax_bp):
    total = subtotal_cents * (1 + tax_bp / 10_000) - coupon_cents
    return round(total, 2)
