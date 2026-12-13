import unittest

from tasksync.sync import LONG_POLL_TIMEOUT_S, next_request_at


class SyncTest(unittest.TestCase):
    def test_asks_again_as_soon_as_the_answer_arrives(self):
        self.assertEqual(next_request_at(100.0), 100.0)

    def test_timeout_stays_under_the_proxy_limit(self):
        self.assertLess(LONG_POLL_TIMEOUT_S, 60)
