"""Read-only price feed."""

_LAST = {"BTC-USD": 64000.0, "ETH-USD": 3100.0, "SOL-USD": 145.0}


def last_price(symbol):
    return _LAST[symbol]


def symbols():
    return sorted(_LAST)
