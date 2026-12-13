"""GET /orders"""
from api.pagination import page_slice


def list_orders(orders, page=0, per_page=20):
    if page < 0:
        raise ValueError("page starts at 0")
    ordered = sorted(orders, key=lambda order: order["placed_at"], reverse=True)
    return {"items": page_slice(ordered, page * per_page, per_page), "page": page, "has_more": (page + 1) * per_page < len(ordered)}
