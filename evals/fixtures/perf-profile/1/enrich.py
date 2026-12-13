import re

from lookup import first_match

REGIONS = [
    {"code": "NA", "name": "North America", "fx_to_usd": 1.0},
    {"code": "EU", "name": "Europe", "fx_to_usd": 1.08},
    {"code": "UK", "name": "United Kingdom", "fx_to_usd": 1.27},
    {"code": "APAC", "name": "Asia Pacific", "fx_to_usd": 0.66},
    {"code": "LATAM", "name": "Latin America", "fx_to_usd": 0.2},
    {"code": "MEA", "name": "Middle East & Africa", "fx_to_usd": 0.27},
]
_SPACES = re.compile(r"\s+")


def clean_names(rows):
    for row in rows:
        row["customer_name"] = _SPACES.sub(" ", row["customer_name"]).strip().title()
    return rows


def add_region(rows):
    for row in rows:
        region = first_match(REGIONS, code=row["region"])
        row["region_name"] = region["name"]
        row["total_usd"] = round(row["total"] * region["fx_to_usd"])
    return rows


def link_refunds(rows):
    for row in rows:
        if row["kind"] != "refund":
            continue
        original = first_match(rows, order_id=row["ref_order_id"])
        row["original_total"] = original["total"]
        row["refund_ratio"] = round(row["total"] / original["total"], 4)
    return rows
