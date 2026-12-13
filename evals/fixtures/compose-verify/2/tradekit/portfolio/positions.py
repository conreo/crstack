from collections import defaultdict

from tradekit.pricing import marks


def from_fills(fills):
    book = defaultdict(float)
    for f in fills:
        book[f["symbol"]] += f["qty"]
    return dict(book)


def market_value(book):
    return {s: q * marks.mark(s) for s, q in book.items()}
