import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.invoices import list_invoices

INVOICES = [{"number": n} for n in range(1001, 1046)]


class ListInvoicesTest(unittest.TestCase):
    def test_pages(self):
        first = list_invoices(INVOICES)
        self.assertEqual((len(first["items"]), first["page"], first["pages"]), (20, 1, 3))
        last = list_invoices(INVOICES, page=3)
        self.assertEqual([invoice["number"] for invoice in last["items"]], [1041, 1042, 1043, 1044, 1045])

    def test_page_must_be_positive(self):
        with self.assertRaises(ValueError):
            list_invoices(INVOICES, page=0)


if __name__ == "__main__":
    unittest.main()
