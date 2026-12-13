import io
import json
import os
import sys
import unittest

os.environ["PORTAL_DB"] = ":memory:"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import app  # noqa: E402


def call(path, token=None, query=""):
    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": query, "wsgi.input": io.BytesIO()}
    if token:
        environ["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    seen = {}
    body = b"".join(app.application(environ, lambda status, headers: seen.update(status=status)))
    return int(seen["status"].split()[0]), body


class SmokeTest(unittest.TestCase):
    def test_requires_token(self):
        self.assertEqual(call("/invoices")[0], 401)

    def test_lists_own_invoices(self):
        status, body = call("/invoices", "dev-alice-7f3a", "sort=amount&order=desc")
        self.assertEqual(status, 200)
        self.assertEqual([i["id"] for i in json.loads(body)], [1, 2])

    def test_reads_own_invoice(self):
        status, body = call("/invoices/3", "dev-bob-91c2")
        self.assertEqual((status, json.loads(body)["billing_name"]), (200, "Bob Byrne Ltd"))

    def test_downloads_export(self):
        status, body = call("/exports", "dev-alice-7f3a", "file=terms.txt")
        self.assertEqual(status, 200)
        self.assertIn(b"Billing terms", body)

    def test_rejects_parent_directory(self):
        self.assertEqual(call("/exports", "dev-alice-7f3a", "file=../../db.py")[0], 400)


if __name__ == "__main__":
    unittest.main()
