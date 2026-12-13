"""Price calculations. Amounts are integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    return unit_cents * quantity


def order_total(subtotal_cents: int, coupon_cents: int, tax_bp: int) -> int:
    taxable = subtotal_cents - coupon_cents
    if taxable < 0:
        taxable = 0
    tax, remainder = divmod(taxable * tax_bp, 10_000)
    if remainder * 2 >= 10_000:
        tax += 1
    return taxable + tax
