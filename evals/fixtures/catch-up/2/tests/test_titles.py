import unittest

from pagekit.titles import display_title


class DisplayTitleTest(unittest.TestCase):
    def test_collapses_whitespace_and_capitalises(self):
        self.assertEqual(display_title("  hello   wide world "), "Hello Wide World")
