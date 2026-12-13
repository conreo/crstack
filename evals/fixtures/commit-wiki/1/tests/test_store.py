import os
import tempfile
import unittest

from tasksync.ids import new_id
from tasksync.store import add_task, open_db, titles


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = open_db(os.path.join(self.dir.name, "tasks.db"))

    def tearDown(self):
        self.db.close()
        self.dir.cleanup()

    def test_journal_is_wal(self):
        self.assertEqual(self.db.execute("PRAGMA journal_mode").fetchone()[0], "wal")

    def test_titles_come_back_in_creation_order(self):
        add_task(self.db, new_id(1_000, 7), "buy milk")
        add_task(self.db, new_id(2_000, 3), "call mum")
        self.assertEqual(titles(self.db), ["buy milk", "call mum"])
