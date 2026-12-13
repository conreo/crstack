import unittest

from shopdata.export import export_rows
from shopdata.store import Store


def make_store() -> Store:
    store = Store()
    store.add_customer(1, "Ada Okoye", "ada@example.org")
    store.add_customer(2, "Ben Suzuki", "ben@example.org")
    store.add_order(100, 1, [500])
    store.add_order(101, 2, [250])
    store.add_order(102, 1, [900])
    return store


class ExportTest(unittest.TestCase):
    def test_row_shape(self):
        rows = export_rows(make_store())
        self.assertEqual(rows[0], {"order": 100, "customer": "Ada Okoye", "email": "ada@example.org", "total": 500})
