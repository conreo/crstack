"""Project CRUD. Every call is scoped to the authenticated user."""
from app.billing import PLANS, plan_of

_LIVE = "deleted_at IS NULL"


def create_project(conn, user_id, name):
    limit = PLANS[plan_of(conn, user_id)]["max_projects"]
    count = conn.execute(f"SELECT COUNT(*) FROM projects WHERE owner_id = ? AND {_LIVE}", (user_id,)).fetchone()[0]
    if limit is not None and count >= limit:
        raise PermissionError("project limit reached for this plan")
    cur = conn.execute("INSERT INTO projects (owner_id, name) VALUES (?, ?)", (user_id, name))
    conn.commit()
    return cur.lastrowid


def list_projects(conn, user_id):
    query = f"SELECT id, name, read_only FROM projects WHERE owner_id = ? AND {_LIVE} ORDER BY id"
    return conn.execute(query, (user_id,)).fetchall()


def _owned(conn, user_id, project_id):
    row = conn.execute(f"SELECT owner_id, read_only FROM projects WHERE id = ? AND {_LIVE}", (project_id,)).fetchone()
    if row is None or row["owner_id"] != user_id:
        raise PermissionError("no such project")
    return row


def rename_project(conn, user_id, project_id, name):
    if _owned(conn, user_id, project_id)["read_only"]:
        raise PermissionError("project is read-only on the current plan")
    conn.execute("UPDATE projects SET name = ? WHERE id = ?", (name, project_id))
    conn.commit()


def delete_project(conn, user_id, project_id):
    _owned(conn, user_id, project_id)
    conn.execute("UPDATE projects SET deleted_at = CURRENT_TIMESTAMP WHERE id = ?", (project_id,))
    conn.commit()
