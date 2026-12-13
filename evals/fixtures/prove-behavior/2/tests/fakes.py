"""Lightweight fakes for unit tests."""


class FakeStore:
    def __init__(self):
        self.rows = {}
        self.saved = []

    def create(self, sub_id, state="trialing"):
        self.rows[sub_id] = {"id": sub_id, "state": state, "failures": 0, "version": 1}
        return self.rows[sub_id]

    def get(self, sub_id):
        return self.rows.get(sub_id)

    def save(self, record):
        self.saved.append(record)
        self.rows[record["id"]] = record
