from tradekit.execution.executor import Executor


class Strategy:
    def __init__(self, executor=None):
        self.executor = executor or Executor()

    def send(self, symbol, qty, price=None):
        return self.executor.submit(symbol, qty, "LMT", price)
