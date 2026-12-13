"""Plans and plan changes."""

PLANS = {
    "free": {"price_cents": 0, "max_projects": 3},
    "pro": {"price_cents": 1200, "max_projects": None},
}


def plan_of(conn, user_id):
    row = conn.execute("SELECT plan FROM subscriptions WHERE user_id = ?", (user_id,)).fetchone()
    return row["plan"] if row else "free"


def change_plan(conn, user_id, plan):
    if plan not in PLANS:
        raise ValueError(f"unknown plan: {plan}")
    conn.execute(
        "INSERT INTO subscriptions (user_id, plan) VALUES (?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET plan = excluded.plan",
        (user_id, plan),
    )
    conn.execute("UPDATE projects SET read_only = 0 WHERE owner_id = ?", (user_id,))
    limit = PLANS[plan]["max_projects"]
    if limit is not None:
        # over the limit after a downgrade: keep the oldest projects editable, the rest stay visible but read-only
        conn.execute(
            "UPDATE projects SET read_only = 1 WHERE owner_id = ? AND deleted_at IS NULL AND id NOT IN "
            "(SELECT id FROM projects WHERE owner_id = ? AND deleted_at IS NULL ORDER BY id LIMIT ?)",
            (user_id, user_id, limit),
        )
    conn.commit()
