from ..portfolio import positions


def closing_prices(fills):
    last = {}
    for f in fills:
        last[f["symbol"]] = f["price"]
    return last


def summarize(fills):
    book = positions.from_fills(fills)
    cash = -sum(f["qty"] * f["price"] for f in fills)
    value = positions.market_value(book)
    return {
        "positions": book,
        "cash": round(cash, 2),
        "market_value": {s: round(v, 2) for s, v in sorted(value.items())},
        "equity": round(cash + sum(value.values()), 2),
    }
