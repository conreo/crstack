"""Fee summary for the finance dashboard."""
from billing.fees import load_fees
from shared.cache import shared_cache


def fee_summary(region, cache=shared_cache):
    lines = cache.get_or_load(("fees", region), lambda: load_fees(region), ttl=600)
    ranked = sorted(lines, key=lambda line: line["rate"], reverse=True)
    summary = {"region": region, "labels": [line["label"] for line in ranked]}
    summary["combined_rate"] = round(sum(line["rate"] for line in ranked), 4)
    return summary
