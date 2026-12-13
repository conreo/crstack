from tradekit.adapters import marketdata
from tradekit.strategies.base import Strategy


class MeanReversion(Strategy):
    def on_bar(self, symbol, mean):
        px = marketdata.last_price(symbol)
        if px < mean * 0.98:
            return self.send(symbol, 0.1, px)
        if px > mean * 1.02:
            return self.send(symbol, -0.1, px)
