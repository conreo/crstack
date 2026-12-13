"""GET /users"""
from api.pagination import page_slice


def list_users(users, page=1, per_page=20):
    if page < 1:
        raise ValueError("page starts at 1")
    ordered = sorted(users, key=lambda user: user["name"])
    return {"items": page_slice(ordered, (page - 1) * per_page, per_page), "page": page}
