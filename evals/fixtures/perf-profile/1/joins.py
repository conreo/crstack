def join_customers(orders, customers):
    """Inner join orders to customers on customer_id."""
    by_customer = {}
    for customer in customers:
        by_customer.setdefault(customer["customer_id"], []).append(customer)
    joined = []
    for order in orders:
        for customer in by_customer.get(order["customer_id"], ()):
            row = dict(order)
            row["customer_name"] = customer["name"]
            row["region"] = customer["region"]
            row["tier"] = customer["tier"]
            joined.append(row)
    return joined
