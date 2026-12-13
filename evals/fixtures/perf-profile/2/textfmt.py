"""Plain-text formatting helpers for statements."""

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_REF_VALUES = {ch: i for i, ch in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $,.-~x")}
_REF_DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LABEL_WIDTH, AMOUNT_WIDTH = 24, 14


def format_line(placed_at, name, qty, unit_cents):
    """One fixed-width statement line: date, product, quantity, total, check ref."""
    date = placed_at[8:10] + " " + MONTHS[int(placed_at[5:7]) - 1] + " " + placed_at[0:4]

    cents = qty * unit_cents
    grouped, seen = "", 0
    for digit in str(cents // 100)[::-1]:
        if seen and seen % 3 == 0:
            grouped = "," + grouped
        grouped = digit + grouped
        seen += 1
    amount = "$" + grouped + "." + ("%02d" % (cents % 100))
    pad = ""
    for _ in range(AMOUNT_WIDTH - len(amount)):
        pad += " "
    amount = pad + amount

    label, width = "", 0
    for ch in name:
        if width == LABEL_WIDTH - 1:
            label += "~"
            width += 1
            break
        label += ch
        width += 1
    while width < LABEL_WIDTH:
        label += " "
        width += 1

    body = date + "  " + label + " x" + ("%3d" % qty) + " " + amount
    check = 0
    for ch in body.upper():
        if ch in _REF_VALUES:
            check = (check * 37 + _REF_VALUES[ch]) % 1296
    return body + "  " + _REF_DIGITS[check // 36] + _REF_DIGITS[check % 36]
