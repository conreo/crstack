"""Local task store."""
import sqlite3

SCHEMA = "CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, title TEXT NOT NULL)"


def open_db(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute(SCHEMA)
    return db


def add_task(db: sqlite3.Connection, task_id: str, title: str) -> None:
    db.execute("INSERT INTO tasks (id, title) VALUES (?, ?)", (task_id, title))
    db.commit()


def titles(db: sqlite3.Connection) -> list[str]:
    return [row[0] for row in db.execute("SELECT title FROM tasks ORDER BY id")]
