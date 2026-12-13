import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.enrich import enrich
from pipeline.load import load
from pipeline.normalize import normalize_record
from pipeline.parse import parse


class StageTests(unittest.TestCase):
    def test_parse_skips_comments_and_blank_lines(self):
        self.assertEqual(parse(["# header", "", '{"a": 1}']), [{"a": 1}])

    def test_normalize_web_record(self):
        rec = normalize_record({"event_id": "w-1", "user_id": " u-1 ", "event": "login", "ts": 5, "source": "web"})
        self.assertEqual(rec, {"event_id": "w-1", "user_id": "u-1", "event": "login", "ts": "5", "source": "web"})

    def test_normalize_mobile_and_partner_keys(self):
        self.assertEqual(normalize_record({"id": "m-1", "uid": "u-2"})["user_id"], "u-2")
        self.assertEqual(normalize_record({"id": "m-2", "userId": "u-3"})["user_id"], "u-3")
        self.assertEqual(normalize_record({"EventID": "p-1", "UserID": "u-4"})["event_id"], "p-1")

    def test_enrich_adds_plan(self):
        out = enrich([{"user_id": "u-1", "event_id": "e"}], {"u-1": {"plan": "pro", "region": "eu"}})
        self.assertEqual((out[0]["plan"], out[0]["region"]), ("pro", "eu"))

    def test_load_deduplicates(self):
        rec = {"user_id": "u-1", "event_id": "e-1", "event": "login", "ts": "5", "source": "web", "plan": "free", "region": ""}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load([rec, dict(rec)], os.path.join(tmp, "out.csv")), 1)


if __name__ == "__main__":
    unittest.main()
