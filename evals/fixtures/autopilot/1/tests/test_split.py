import unittest

from splitpay import split_even


class SplitEvenTest(unittest.TestCase):
    def test_divisible_amount(self):
        self.assertEqual(split_even(900, 3), [300, 300, 300])

    def test_single_payer(self):
        self.assertEqual(split_even(1234, 1), [1234])

    def test_rejects_zero_parts(self):
        with self.assertRaises(ValueError):
            split_even(100, 0)
