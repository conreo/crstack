"""Generic order pricing engine.

    price_order(config, order, services) -> dict

`config` is a parsed pricing config (config.json is the one production runs).
`order` is the per-request input:

    {"region": "EU", "tier": "vip", "coupon": "WELCOME5", "tax_exempt": False,
     "items": [{"sku": "WIDGET", "qty": 2},
               {"bundle": "starter", "items": [{"sku": "CABLE", "qty": 3}, ...]}]}

Bundles may nest, up to config["max_depth"] levels. `services.fetch_tax_rate(region)`
asks the tax provider for the current rate; every call is metered and billed.
"""


class PricingError(Exception):
    pass


class DepthError(PricingError):
    pass


def _line_total(config, node, depth):
    if depth > config["max_depth"]:
        raise DepthError(f"items nested deeper than {config['max_depth']}")
    if "items" in node:
        total = 0.0
        for child in node["items"]:
            total += _line_total(config, child, depth + 1)
        return total * config["bundles"][node["bundle"]]
    price = config["prices"][node["sku"]]
    qty = node["qty"]
    if type(qty) is not int or qty <= 0:
        raise PricingError(f"bad quantity for {node['sku']}: {qty!r}")
    return price * qty


def _tax_rate(order, state, services):
    if "rate" not in state:
        state["rate"] = services.fetch_tax_rate(order["region"])
    return state["rate"]


def _sum_items(config, step, order, state, services):
    subtotal = 0.0
    for item in order["items"]:
        subtotal += _line_total(config, item, 1)
    state["amount"] = subtotal


def _percent_off(config, step, order, state, services):
    state["amount"] = state["amount"] * (1 - step["pct"] / 100)


def _flat_off(config, step, order, state, services):
    state["amount"] = max(0.0, state["amount"] - step["amount"])


def _promo(config, step, order, state, services):
    pct = config[step["table"]].get(order.get("promo"), 0)
    state["amount"] = state["amount"] * (1 - pct / 100)


def _cap(config, step, order, state, services):
    state["amount"] = min(state["amount"], step["max"])


def _tier(config, step, order, state, services):
    state["amount"] = state["amount"] * step["multipliers"].get(order.get("tier"), step["default"])


def _fees(config, step, order, state, services):
    for fee in config["fees"]:
        if fee.get("enabled", True):
            state["amount"] += fee["amount"]


def _surcharge(config, step, order, state, services):
    state["amount"] += config["regions"][order["region"]]["surcharge"]


def _tax(config, step, order, state, services):
    if not order.get("tax_exempt"):
        state["tax"] = state["amount"] * _tax_rate(order, state, services)


def _coupon(config, step, order, state, services):
    code = order.get("coupon")
    if code is None:
        return
    if code not in config["coupons"]:
        raise PricingError(f"unknown coupon {code!r}")
    state["amount"] = max(0.0, state["amount"] - config["coupons"][code])


def _report(config, step, order, state, services):
    state["tax_pct"] = round(_tax_rate(order, state, services) * 100, 2)


STEPS = {
    "sum_items": _sum_items, "percent_off": _percent_off, "flat_off": _flat_off, "promo": _promo,
    "cap": _cap, "tier": _tier, "fees": _fees, "surcharge": _surcharge, "tax": _tax,
    "coupon": _coupon, "report": _report,
}


def price_order(config, order, services):
    state = {"amount": 0.0, "tax": 0.0}
    for step in config["pipeline"]:
        if not step.get("enabled", True):
            continue
        feature = step.get("if_feature")
        if feature is not None and not config["features"].get(feature, False):
            continue
        STEPS[step["op"]](config, step, order, state, services)
    return {
        "currency": config["currency"],
        "net": state["amount"],
        "tax": round(state["tax"], 2),
        "tax_pct": state["tax_pct"],
        "total": round(state["amount"] + state["tax"], 2),
    }
