import unittest

from src.core_calc import evaluate, mean, parse_number, weighted_mean


class CoreCalcTest(unittest.TestCase):
    def test_mean(self):
        self.assertEqual(mean([1.0, 2.0, 6.0]), 3.0)
        self.assertIsNone(mean([]))

    def test_parse_number(self):
        self.assertEqual(parse_number("2.5"), 2.5)
        self.assertIsNone(parse_number("two"))

    def test_evaluate_number(self):
        self.assertEqual(evaluate("3"), 3)

    def test_evaluate_arithmetic(self):
        self.assertEqual(evaluate("2 + 3 * 4"), 14)

    def test_weighted_mean(self):
        self.assertEqual(weighted_mean([1.0, 3.0], [1, 1]), 2.0)
