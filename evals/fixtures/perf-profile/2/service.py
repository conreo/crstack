"""Statement endpoint: GET /customers/<id>/statement."""
import os
import sqlite3

import seed
from textfmt import format_line


def connect():
    if not os.path.exists(seed.DB_PATH):
        seed.build()
    return sqlite3.connect(seed.DB_PATH)


def customer_statement(conn, customer_id):
    orders = conn.execute(
        "SELECT id, placed_at, status FROM orders WHERE customer_id = ? ORDER BY placed_at DESC, id DESC",
        (customer_id,),
    ).fetchall()
    lines, total_cents = [], 0
    for order_id, placed_at, status in orders:
        items = conn.execute(
            "SELECT sku, qty, unit_cents FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
        ).fetchall()
        for sku, qty, unit_cents in items:
            name = conn.execute("SELECT name FROM products WHERE sku = ?", (sku,)).fetchone()[0]
            lines.append(format_line(placed_at, name, qty, unit_cents))
            if status == "paid":
                total_cents += qty * unit_cents
    return {"customer_id": customer_id, "orders": len(orders), "lines": lines, "total_cents": total_cents}
