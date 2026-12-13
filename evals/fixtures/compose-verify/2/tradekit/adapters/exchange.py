"""Venue order entry."""

SENT = []


def place_order(symbol, qty, order_type="LMT", price=None):
    order = {"symbol": symbol, "qty": qty, "type": order_type, "price": price}
    SENT.append(order)
    return len(SENT)
