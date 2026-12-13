"""In-memory order store. Stands in for the real database in tests and exports."""


class Store:
    def __init__(self) -> None:
        self.customers: dict[int, dict] = {}
        self.orders: list[dict] = []
        self.customer_reads = 0

    def add_customer(self, customer_id: int, name: str, email: str) -> None:
        self.customers[customer_id] = {"name": name, "email": email}

    def add_order(self, order_id: int, customer_id: int, item_cents: list[int]) -> None:
        self.orders.append({"id": order_id, "customer_id": customer_id, "items": item_cents})

    def load_customer(self, customer_id: int) -> dict:
        """One round trip to the database per call."""
        self.customer_reads += 1
        return dict(self.customers[customer_id])

    def list_orders(self) -> list[dict]:
        rows = []
        for order in self.orders:
            for _item in order["items"]:
                rows.append({"id": order["id"], "customer_id": order["customer_id"], "total": sum(order["items"])})
        return rows
