import unittest

from durations import parse_duration


class ParseDurationTest(unittest.TestCase):
    def test_units(self):
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration("10m"), 600)
        self.assertEqual(parse_duration("2h"), 7200)

    def test_case_and_whitespace(self):
        self.assertEqual(parse_duration(" 2H "), 7200)

    def test_rejects_garbage(self):
        for bad in ("", "abc", "10x", "-5s"):
            with self.assertRaises(ValueError):
                parse_duration(bad)

    def test_fractional(self):
        self.assertEqual(parse_duration("1.5h"), 5400)


if __name__ == "__main__":
    unittest.main()
