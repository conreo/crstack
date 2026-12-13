#!/usr/bin/env python3
"""Nightly ingestion: raw event export -> warehouse CSV."""
import argparse
import json
import os

from pipeline.enrich import enrich
from pipeline.load import load
from pipeline.normalize import normalize
from pipeline.parse import parse


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("events")
    ap.add_argument("--accounts", default="data/accounts.json")
    ap.add_argument("--out", default="out/events.csv")
    args = ap.parse_args(argv)

    with open(args.events) as fh:
        records = parse(fh)
    records = normalize(records)
    with open(args.accounts) as fh:
        records = enrich(records, json.load(fh))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    count = load(records, args.out)
    print(f"loaded {count} rows -> {args.out}")


if __name__ == "__main__":
    main()
