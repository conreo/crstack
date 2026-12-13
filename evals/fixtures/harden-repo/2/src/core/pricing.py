"""Price calculations. Amounts are integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    return unit_cents * quantity
