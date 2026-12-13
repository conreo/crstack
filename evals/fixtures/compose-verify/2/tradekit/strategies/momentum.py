"""Momentum: buy strength.

Orders go through tradekit.execution.executor, never tradekit.adapters.exchange.
"""
from tradekit.adapters import marketdata
from tradekit.strategies.base import Strategy


class Momentum(Strategy):
    def on_bar(self, symbol, prev_close):
        px = marketdata.last_price(symbol)
        if px > prev_close * 1.01:
            return self.send(symbol, 0.1, px)
