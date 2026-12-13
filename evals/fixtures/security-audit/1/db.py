"""SQLite access. The database is created and seeded on first use."""
import os
import sqlite3

DB_PATH = os.environ.get("PORTAL_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "portal.db")
_conn = None

SCHEMA = """
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL);
CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id));
CREATE TABLE invoices (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), issued_on TEXT NOT NULL,
  amount_cents INTEGER NOT NULL, billing_name TEXT, billing_address TEXT, memo TEXT);
"""

DEV_SEED = """
INSERT INTO users VALUES (1, 'alice@example.test'), (2, 'bob@example.test'), (3, 'carol@example.test');
INSERT INTO sessions VALUES ('dev-alice-7f3a', 1), ('dev-bob-91c2', 2), ('dev-carol-5be8', 3);
INSERT INTO invoices VALUES
  (1, 1, '2024-04-02', 129900, 'Alice Arden', '4 Quay Rd, Leith', 'Annual plan'),
  (2, 1, '2024-05-02', 4900,   'Alice Arden', '4 Quay Rd, Leith', 'Extra seat'),
  (3, 2, '2024-04-11', 59900,  'Bob Byrne Ltd', '77 Mill Lane, Cork', 'VAT IE1234567T - net 30'),
  (4, 3, '2024-03-28', 249900, 'Carol Chen', '9 Elm Court, Bath', 'PO 88213'),
  (5, 3, '2024-05-19', 9900,   'Carol Chen', '9 Elm Court, Bath', 'Support add-on');
"""


def conn():
    global _conn
    if _conn is None:
        fresh = DB_PATH == ":memory:" or not os.path.exists(DB_PATH)
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        if fresh:
            _conn.executescript(SCHEMA + DEV_SEED)
            _conn.commit()
    return _conn
