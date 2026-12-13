"""The ledger service: source of truth for balances. Publishes one message per posting."""
import itertools


class Ledger:
    def __init__(self, bus):
        self._bus = bus
        self._ids = itertools.count(1)
        self._seq = {}
        self.balances = {}

    def _post(self, kind, account, amount):
        self._seq[account] = self._seq.get(account, 0) + 1
        self._bus.publish({"id": f"e{next(self._ids)}", "account": account, "seq": self._seq[account],
                           "kind": kind, "amount": amount})

    def deposit(self, account, amount):
        self.balances[account] = self.balances.get(account, 0) + amount
        self._post("deposit", account, amount)

    def withdraw(self, account, amount):
        if amount > self.balances.get(account, 0):
            raise ValueError("insufficient funds")
        self.balances[account] -= amount
        self._post("withdraw", account, amount)
