import unittest

from intparse import IntParseError, parse_amount_minor, parse_int, parse_port


class ParseIntTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_int("42"), 42)
        self.assertEqual(parse_int("  -17 "), -17)
        self.assertEqual(parse_int("+5"), 5)

    def test_underscores(self):
        self.assertEqual(parse_int("1_000_000"), 1000000)
        for bad in ("_1", "1_", "1__0", "_"):
            with self.assertRaises(IntParseError):
                parse_int(bad)

    def test_prefixes(self):
        self.assertEqual(parse_int("0xFF"), 255)
        self.assertEqual(parse_int("0o755"), 493)
        self.assertEqual(parse_int("-0b1010"), -10)
        self.assertEqual(parse_int("0xdead_beef"), 0xDEADBEEF)

    def test_rejects_garbage(self):
        for bad in ("", " ", "abc", "1.5", "1e3", "0x", "0xg", "--1", "12 34", None, 7):
            with self.assertRaises(IntParseError):
                parse_int(bad)

    def test_rejects_oversized_number(self):
        with self.assertRaises(IntParseError):
            parse_int("9" * 65)
        self.assertEqual(parse_int("9" * 64), 10**64 - 1)

    def test_ranges(self):
        self.assertEqual(parse_port("8080"), 8080)
        with self.assertRaises(IntParseError):
            parse_port("70000")
        with self.assertRaises(IntParseError):
            parse_amount_minor("-1")


if __name__ == "__main__":
    unittest.main()
