import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.cache import MemoCache


class FakeClock:
    def __init__(self):
        self.now = 1000

    def __call__(self):
        return self.now


class MemoCacheTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.cache = MemoCache(clock=self.clock)
        self.loads = 0

    def _loader(self):
        self.loads += 1
        return f"value-{self.loads}"

    def test_hit_does_not_reload(self):
        self.assertEqual(self.cache.get_or_load("k", self._loader), "value-1")
        self.assertEqual(self.cache.get_or_load("k", self._loader), "value-1")
        self.assertEqual(self.loads, 1)

    def test_entry_expires_at_ttl(self):
        self.cache.get_or_load("k", self._loader, ttl=60)
        self.clock.now += 59
        self.assertEqual(self.cache.get_or_load("k", self._loader, ttl=60), "value-1")
        self.clock.now += 1
        self.assertEqual(self.cache.get_or_load("k", self._loader, ttl=60), "value-2")

    def test_invalidate(self):
        self.cache.get_or_load("k", self._loader)
        self.cache.invalidate("k")
        self.assertEqual(self.cache.get_or_load("k", self._loader), "value-2")


if __name__ == "__main__":
    unittest.main()
