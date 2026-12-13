import unittest

from tasksync.ids import created_day, new_id


class IdTest(unittest.TestCase):
    def test_ids_sort_by_creation_time(self):
        self.assertLess(new_id(1_000, 99), new_id(2_000, 1))

    def test_created_day(self):
        late_evening = 1_794_180_600_000  # 2026-11-08 23:30:00 UTC
        self.assertEqual(created_day(new_id(late_evening, 0)), "2026-11-08")
