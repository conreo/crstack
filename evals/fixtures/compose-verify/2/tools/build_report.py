#!/usr/bin/env python3
"""Build dist/daily_report.json from data/fills.csv."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tradekit.reporting import pnl  # noqa: E402
from tradekit.risk import limits  # noqa: E402


def load_fills():
    with open(ROOT / "data" / "fills.csv", newline="") as fh:
        return [
            {"ts": r["ts"], "symbol": r["symbol"], "qty": float(r["qty"]), "price": float(r["price"])}
            for r in csv.DictReader(fh)
        ]


def main():
    fills = load_fills()
    report = pnl.summarize(fills)
    report["currency"] = limits.load()["report_currency"]
    report["fills"] = len(fills)
    out = ROOT / "dist" / "daily_report.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
