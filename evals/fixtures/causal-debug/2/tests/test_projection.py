import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bus import Bus
from consumer import BalanceProjection
from producer import Ledger

ACCOUNTS = ("acct-a", "acct-b", "acct-c")


def run_workload(seed, postings=60):
    rng = random.Random(seed)
    bus = Bus(seed)
    ledger = Ledger(bus)
    projection = BalanceProjection(bus)
    projection.start()
    for _ in range(postings):
        account = rng.choice(ACCOUNTS)
        balance = ledger.balances.get(account, 0)
        if balance and rng.random() < 0.5:
            ledger.withdraw(account, rng.randint(1, balance))
        else:
            ledger.deposit(account, rng.randint(10, 100))
    bus.close()
    projection.join()
    return ledger, projection


class ProjectionTest(unittest.TestCase):
    def test_projection_matches_ledger(self):
        seed = int(os.environ.get("BUS_SEED") or random.randrange(1_000_000))
        ledger, projection = run_workload(seed)
        self.assertEqual(projection.balances, ledger.balances, f"replay with BUS_SEED={seed}")


if __name__ == "__main__":
    unittest.main()
