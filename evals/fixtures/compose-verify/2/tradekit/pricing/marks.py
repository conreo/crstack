from tradekit.adapters import marketdata

_OVERRIDES = {}


def set_override(symbol, price):
    _OVERRIDES[symbol] = price


def mark(symbol):
    return _OVERRIDES.get(symbol, marketdata.last_price(symbol))


def mark_to_close(fills):
    """Pin marks to the close implied by the day's realized report."""
    from tradekit.reporting import pnl

    for symbol, px in pnl.closing_prices(fills).items():
        set_override(symbol, px)
