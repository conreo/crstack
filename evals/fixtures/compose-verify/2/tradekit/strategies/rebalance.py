from tradekit.portfolio import positions
from tradekit.strategies.base import Strategy


class Rebalance(Strategy):
    def __init__(self, targets, executor=None):
        super().__init__(executor)
        self.targets = targets

    def on_fills(self, fills):
        book = positions.from_fills(fills)
        for symbol, target in self.targets.items():
            delta = target - book.get(symbol, 0.0)
            if abs(delta) > 1e-9:
                self.send(symbol, delta)

    def flatten(self, fills):
        """End-of-day: close everything at market."""
        from ..adapters import exchange as venue

        book = positions.from_fills(fills)
        return [venue.place_order(s, -q, "MKT") for s, q in sorted(book.items()) if q]
