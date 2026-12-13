from tradekit.adapters import exchange
from tradekit.risk import gate


class Executor:
    def submit(self, symbol, qty, order_type="LMT", price=None):
        gate.check(symbol, qty)
        return exchange.place_order(symbol, qty, order_type, price)
