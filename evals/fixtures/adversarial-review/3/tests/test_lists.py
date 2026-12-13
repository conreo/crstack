import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.orders import list_orders
from api.users import list_users

USERS = [{"name": f"user{i:02d}"} for i in range(25)]
ORDERS = [{"id": i, "placed_at": i} for i in range(25)]


class ListEndpointsTest(unittest.TestCase):
    def test_users_first_and_second_page(self):
        self.assertEqual(len(list_users(USERS, page=1)["items"]), 20)
        self.assertEqual(len(list_users(USERS, page=2)["items"]), 5)

    def test_orders_first_and_second_page(self):
        first = list_orders(ORDERS)
        self.assertEqual((len(first["items"]), first["has_more"]), (20, True))
        second = list_orders(ORDERS, page=1)
        self.assertEqual((len(second["items"]), second["has_more"]), (5, False))


if __name__ == "__main__":
    unittest.main()
