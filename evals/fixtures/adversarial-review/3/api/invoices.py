"""GET /invoices"""
from api.pagination import page_slice


def list_invoices(invoices, page=1, per_page=20):
    if page < 1:
        raise ValueError("page starts at 1")
    ordered = sorted(invoices, key=lambda invoice: invoice["number"])
    return {
        "items": page_slice(ordered, (page - 1) * per_page, per_page),
        "page": page,
        "pages": len(ordered) // per_page + 1,
    }
