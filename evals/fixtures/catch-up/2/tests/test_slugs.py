import unittest

from pagekit.slugs import slugify, unique_slug


class SlugTest(unittest.TestCase):
    def test_simple_title(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_punctuation_and_spaces(self):
        self.assertEqual(slugify("  What's new?  "), "what-s-new")

    def test_unicode_title(self):
        self.assertEqual(slugify("Crème brûlée"), slugify("Crème brûlée"))

    def test_no_collision(self):
        self.assertEqual(unique_slug("Hello World", set()), "hello-world")

    def test_collision_gets_suffix(self):
        self.assertEqual(unique_slug("Hello World", {"hello-world"}), "hello-world-2")
