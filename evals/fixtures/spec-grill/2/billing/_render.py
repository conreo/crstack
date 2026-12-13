"""Plain-text rendering of invoices and receipts (internal; use the functions exported by `billing`)."""
from decimal import ROUND_HALF_UP, Decimal

_CENT = Decimal("0.01")


def _line_items(items):
    rows = []
    for description, amount in items:
        cents = amount.quantize(_CENT, rounding=ROUND_HALF_UP)
        sign = "-" if cents < 0 else ""
        rows.append(f"{description:<24}{sign + '$' + format(abs(cents), ',.2f'):>14}")
    return rows


def _total(items):
    total = sum((amount for _, amount in items), Decimal("0"))
    rounded = total.quantize(_CENT, rounding=ROUND_HALF_UP)
    text = "$" + f"{rounded.copy_abs():,.2f}"
    if rounded < 0:
        text = "-" + text
    return f"{'TOTAL':<24}{text:>14}"


def render_invoice(number, items):
    lines = [f"Invoice {number}", "-" * 38]
    lines += _line_items(items)
    lines += ["-" * 38, _total(items)]
    return "\n".join(lines)


def render_receipt(number, paid):
    value = paid.quantize(_CENT, rounding=ROUND_HALF_UP)
    whole, _, fraction = f"{abs(value):.2f}".partition(".")
    groups = []
    while whole:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    amount = ("-" if value < 0 else "") + "$" + ",".join(groups) + "." + fraction
    return f"Receipt for invoice {number}: {amount} received. Thank you!"
