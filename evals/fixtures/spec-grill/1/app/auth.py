"""Request authentication: one API key per user."""
import secrets


def create_user(conn, email):
    cur = conn.execute("INSERT INTO users (email, api_key) VALUES (?, ?)", (email.lower(), secrets.token_hex(16)))
    conn.commit()
    return cur.lastrowid


def user_for_api_key(conn, api_key):
    row = conn.execute("SELECT id, email FROM users WHERE api_key = ?", (api_key,)).fetchone()
    if row is None:
        raise PermissionError("unknown API key")
    return row
