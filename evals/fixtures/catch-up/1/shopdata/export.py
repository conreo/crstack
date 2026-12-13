"""CSV-ready export of all orders."""


def export_rows(store) -> list[dict]:
    rows = []
    for order in store.list_orders():
        customer = store.load_customer(order["customer_id"])
        rows.append({"order": order["id"], "customer": customer["name"],
                     "email": customer["email"], "total": order["total"]})
    return rows
