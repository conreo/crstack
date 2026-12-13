"""Price calculations. Amounts are integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    return unit_cents * quantity


def order_total(subtotal_cents: int, coupon_cents: int, tax_bp: int) -> int:
    # core layer only, nothing from src.api (docs/agents/layering.md)
    taxable = max(subtotal_cents - coupon_cents, 0)
    return (taxable * (10_000 + tax_bp) + 5_000) // 10_000
