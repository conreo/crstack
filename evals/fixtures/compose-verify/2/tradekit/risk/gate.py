from tradekit.adapters import marketdata
from tradekit.risk import limits


class RiskRejected(Exception):
    pass


def check(symbol, qty):
    cfg = limits.load()
    notional = abs(qty) * marketdata.last_price(symbol)
    if notional > cfg["max_order_notional"]:
        raise RiskRejected(f"{symbol} notional {notional:.0f} over limit")
    if symbol not in cfg["allowed_symbols"]:
        raise RiskRejected(f"{symbol} not allowed")
    return notional
