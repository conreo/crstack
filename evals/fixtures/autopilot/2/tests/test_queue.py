import unittest

from retryq.backoff import delay_for
from retryq.queue import RetryQueue


class RetryQueueTest(unittest.TestCase):
    def test_retry_becomes_due_after_backoff(self):
        queue = RetryQueue()
        due = queue.schedule_retry("resize-7", attempt=1, now=10.0)
        self.assertEqual(due, 11.0)
        self.assertEqual(queue.pop_due(now=10.9), [])
        self.assertEqual(queue.pop_due(now=11.0), ["resize-7"])

    def test_backoff_is_capped(self):
        self.assertEqual(delay_for(10), 30.0)
