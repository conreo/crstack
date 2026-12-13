"""How production calls the engine. Run: python3 example.py"""
import json

from engine import price_order


class Services:
    def fetch_tax_rate(self, region):
        return {"US": 0.0725, "EU": 0.21, "APAC": 0.1}[region]


if __name__ == "__main__":
    with open("config.json") as f:
        config = json.load(f)
    order = {
        "region": "EU", "tier": "vip", "coupon": "WELCOME5",
        "items": [
            {"sku": "WIDGET", "qty": 2},
            {"bundle": "starter", "items": [{"sku": "CABLE", "qty": 3}, {"sku": "ADAPTER", "qty": 1}]},
        ],
    }
    print(price_order(config, order, Services()))
