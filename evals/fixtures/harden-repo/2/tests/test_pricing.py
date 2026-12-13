import unittest

from src.core.pricing import line_total


class PricingTest(unittest.TestCase):
    def test_line_total(self):
        self.assertEqual(line_total(250, 3), 750)
