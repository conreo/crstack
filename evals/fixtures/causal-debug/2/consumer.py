"""Read model: per-account balances kept in step with the ledger topic."""
import threading
import time


class BalanceProjection:
    def __init__(self, bus):
        self._bus = bus
        self.balances = {}
        self.rejected = 0
        self._lock = threading.Lock()
        self._last_id = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def join(self, timeout=10):
        self._thread.join(timeout)

    def _run(self):
        while True:
            message = self._bus.queue.get()
            if message is None:
                return
            time.sleep(0.001)
            with self._lock:
                self._apply(message)

    def _apply(self, message):
        if message["id"] == self._last_id:
            return
        self._last_id = message["id"]
        account, amount = message["account"], message["amount"]
        balance = self.balances.get(account, 0)
        if message["kind"] == "deposit":
            self.balances[account] = balance + amount
        elif message["kind"] == "withdraw":
            if amount > balance:
                self.rejected += 1
                return
            self.balances[account] = balance - amount
