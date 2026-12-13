import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from billing.invoice import build_invoice
from billing.report import fee_summary
from catalog.rates import convert


class FakeCache:
    """Stand-in for MemoCache so tests don't share state."""

    def __init__(self):
        self._data = {}

    def get_or_load(self, key, loader, ttl=300):
        if key not in self._data:
            self._data[key] = loader()
        return copy.deepcopy(self._data[key])


class BillingTest(unittest.TestCase):
    def setUp(self):
        self.cache = FakeCache()

    def test_small_invoice(self):
        self.assertEqual(build_invoice("EU", 100, cache=self.cache)["total"], 103.3)

    def test_large_invoice_gets_review_fee(self):
        invoice = build_invoice("EU", 2000, cache=self.cache)
        self.assertEqual([fee["label"] for fee in invoice["fees"]], ["processing", "vat handling", "large order review"])
        self.assertEqual(invoice["total"], 2070.0)

    def test_small_invoice_after_large_one(self):
        build_invoice("EU", 2000, cache=self.cache)
        self.assertEqual(build_invoice("EU", 100, cache=self.cache)["total"], 103.3)

    def test_fee_summary(self):
        self.assertEqual(fee_summary("EU", cache=self.cache)["combined_rate"], 0.033)

    def test_convert(self):
        self.assertEqual(convert(50, "USD", cache=self.cache), 54.0)


if __name__ == "__main__":
    unittest.main()
