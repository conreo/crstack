"""Invoice totals."""
from billing.fees import load_fees
from shared.cache import shared_cache

LARGE_ORDER = 1000


def _fee_lines(region, cache):
    return cache.get_or_load(("fees", region), lambda: load_fees(region), ttl=600)


def _with_review_fee(lines, amount):
    if amount >= LARGE_ORDER:
        lines.append({"label": "large order review", "rate": 0.002})
    return lines


def build_invoice(region, amount, cache=shared_cache):
    lines = _with_review_fee(_fee_lines(region, cache), amount)
    fees = [{"label": line["label"], "amount": round(amount * line["rate"], 2)} for line in lines]
    total = round(amount + sum(fee["amount"] for fee in fees), 2)
    return {"region": region, "subtotal": amount, "fees": fees, "total": total}
