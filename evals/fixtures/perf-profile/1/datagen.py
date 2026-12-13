"""Deterministic synthetic customers and orders (no files, no randomness module)."""

FIRST = ["ada", "bela", "chen", "dara", "emil", "fatou", "goran", "hana", "ivo", "june"]
LAST = ["ng", "okafor", "petrov", "quinn", "rossi", "sato", "tran", "usman", "vega", "wolf"]
REGION_CODES = ["NA", "EU", "UK", "APAC", "LATAM", "MEA"]


class Lcg:
    def __init__(self, seed):
        self.state = seed & 0xFFFFFFFFFFFFFFFF

    def below(self, n):
        self.state = (self.state * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return (self.state >> 33) % n


def make(n_orders, seed=7):
    rng = Lcg(seed)
    customers = []
    for i in range(max(1, n_orders // 4)):
        name = f"{FIRST[rng.below(10)]}   {LAST[rng.below(10)]} "
        customers.append({"customer_id": f"C{i:06d}", "name": name,
                          "region": REGION_CODES[rng.below(6)], "tier": ("std", "plus", "pro")[rng.below(3)]})
    orders = []
    for i in range(n_orders):
        order = {"order_id": f"O{i:07d}", "customer_id": f"C{rng.below(len(customers)):06d}",
                 "kind": "sale", "total": 500 + rng.below(250000), "ref_order_id": None}
        roll = rng.below(100)
        if i > 10 and roll < 30:
            order["kind"] = "refund"
            order["ref_order_id"] = orders[rng.below(i)]["order_id"]
            order["total"] = 100 + rng.below(40000)
        elif i > 10 and roll < 32:
            order["order_id"] = orders[rng.below(i)]["order_id"]
            order["kind"] = "amendment"
        orders.append(order)
    return customers, orders
