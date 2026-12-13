import unittest

from splitpay import render_statement


class StatementTest(unittest.TestCase):
    def test_divisible_amount(self):
        text = render_statement(900, ["ana", "bo", "cy"])
        self.assertEqual(text, "ana: 3.00\nbo: 3.00\ncy: 3.00\ntotal: 9.00")
