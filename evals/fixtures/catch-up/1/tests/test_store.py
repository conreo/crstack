import unittest

from shopdata.store import Store


class StoreTest(unittest.TestCase):
    def test_load_customer_counts_reads(self):
        store = Store()
        store.add_customer(1, "Ada Okoye", "ada@example.org")
        store.load_customer(1)
        store.load_customer(1)
        self.assertEqual(store.customer_reads, 2)
