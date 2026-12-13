import unittest

from app.cache import Cache


class CacheTest(unittest.TestCase):
    def test_entry_expires_after_ttl(self):
        cache = Cache(ttl_s=10)
        cache.put("a", 1, now=0.0)
        self.assertEqual(cache.get("a", now=10.0), 1)
        self.assertIsNone(cache.get("a", now=10.5))

    def test_first_entry_is_dropped_when_full(self):
        cache = Cache(max_entries=2)
        for now, key in enumerate("abc"):
            cache.put(key, key.upper(), now=now)
        self.assertIsNone(cache.get("a", now=3))
        self.assertEqual(cache.get("b", now=3), "B")
