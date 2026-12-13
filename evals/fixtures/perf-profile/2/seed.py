#!/usr/bin/env python3
"""Create shop.db with deterministic demo data (about one second)."""
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop.db")
N_CUSTOMERS, N_PRODUCTS, ORDERS_PER_CUSTOMER, ITEMS_PER_ORDER = 1000, 300, 10, 3

SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE products (id INTEGER PRIMARY KEY, sku TEXT NOT NULL, name TEXT NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, placed_at TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, sku TEXT NOT NULL,
                          qty INTEGER NOT NULL, unit_cents INTEGER NOT NULL);
"""


def _stream(seed):
    state = seed
    while True:
        state = (state * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        yield state >> 33


def build(path=DB_PATH):
    if os.path.exists(path):
        os.remove(path)
    rnd = _stream(2024)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO customers VALUES (?, ?)", [(i, f"Customer {i:04d}") for i in range(1, N_CUSTOMERS + 1)])
    conn.executemany("INSERT INTO products VALUES (?, ?, ?)",
                     [(i, f"SKU-{i * 7919 % 100000:05d}", f"Widget model {i:03d}") for i in range(1, N_PRODUCTS + 1)])
    orders, items = [], []
    for n in range(N_CUSTOMERS * ORDERS_PER_CUSTOMER):
        order_id = n + 1
        day = 1 + next(rnd) % 28
        orders.append((order_id, 1 + next(rnd) % N_CUSTOMERS, f"2024-{1 + next(rnd) % 12:02d}-{day:02d}",
                       ("paid", "paid", "paid", "refunded")[next(rnd) % 4]))
        for _ in range(ITEMS_PER_ORDER):
            product = 1 + next(rnd) % N_PRODUCTS
            items.append((order_id, f"SKU-{product * 7919 % 100000:05d}", 1 + next(rnd) % 5, 199 + next(rnd) % 250000))
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", orders)
    conn.executemany("INSERT INTO order_items (order_id, sku, qty, unit_cents) VALUES (?, ?, ?, ?)", items)
    conn.commit()
    conn.close()
    return path


if __name__ == "__main__":
    print("wrote", build())
