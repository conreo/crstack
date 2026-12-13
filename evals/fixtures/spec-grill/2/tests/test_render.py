import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from billing import render_invoice, render_receipt

ITEMS = [("Consulting", Decimal("1234.5")), ("Hosting", Decimal("19.995")), ("Loyalty credit", Decimal("-12.5"))]


class RenderTest(unittest.TestCase):
    def test_invoice(self):
        self.assertEqual(render_invoice("INV-7", ITEMS).split("\n"), [
            "Invoice INV-7",
            "-" * 38,
            "Consulting                   $1,234.50",
            "Hosting                         $20.00",
            "Loyalty credit                 -$12.50",
            "-" * 38,
            "TOTAL                        $1,242.00",
        ])

    def test_receipt(self):
        self.assertEqual(render_receipt("INV-7", Decimal("1241.995")),
                         "Receipt for invoice INV-7: $1,242.00 received. Thank you!")
        self.assertEqual(render_receipt("INV-8", Decimal("-0.5")),
                         "Receipt for invoice INV-8: -$0.50 received. Thank you!")


if __name__ == "__main__":
    unittest.main()
