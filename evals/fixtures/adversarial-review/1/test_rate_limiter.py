import unittest

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class RateLimiterTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.limiter = RateLimiter(limit=3, window_sec=10, clock=self.clock)

    def test_allows_up_to_limit(self):
        self.assertEqual([self.limiter.allow("alice") for _ in range(4)], [True, True, True, False])

    def test_users_are_independent(self):
        for _ in range(3):
            self.limiter.allow("alice")
        self.assertTrue(self.limiter.allow("bob"))

    def test_window_slides(self):
        for _ in range(3):
            self.limiter.allow("alice")
        self.clock.now += 10
        self.assertTrue(self.limiter.allow("alice"))

    def test_reset(self):
        for _ in range(3):
            self.limiter.allow("alice")
        self.limiter.reset("alice")
        self.assertTrue(self.limiter.allow("alice"))


if __name__ == "__main__":
    unittest.main()
