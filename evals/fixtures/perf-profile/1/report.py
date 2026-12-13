import hashlib
import json


def summarize(rows):
    regions = {}
    for row in rows:
        agg = regions.setdefault(row["region_name"], {"orders": 0, "sales_usd": 0, "refunds_usd": 0, "full_refunds": 0})
        agg["orders"] += 1
        if row["kind"] == "refund":
            agg["refunds_usd"] += row["total_usd"]
            agg["full_refunds"] += row["refund_ratio"] >= 1.0
        else:
            agg["sales_usd"] += row["total_usd"]
    return dict(sorted(regions.items()))


def checksum(rows, summary):
    ordered = sorted(rows, key=lambda r: (r["region"], -r["total_usd"], r["order_id"], r["kind"], r["total"]))
    blob = json.dumps({"rows": ordered, "summary": summary}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()
