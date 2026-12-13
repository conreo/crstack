#!/usr/bin/env python3
"""Nightly order pipeline: join orders to customers, enrich, summarize.

usage: python3 run_pipeline.py --rows 2000
"""
import argparse
import json
import time

import datagen
import enrich
import joins
import report


def run(n_rows, seed=7):
    customers, orders = datagen.make(n_rows, seed)
    rows = joins.join_customers(orders, customers)
    enrich.clean_names(rows)
    enrich.add_region(rows)
    enrich.link_refunds(rows)
    summary = report.summarize(rows)
    return rows, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=2000)
    parser.add_argument("--summary", action="store_true", help="print the per-region summary")
    args = parser.parse_args()
    started = time.perf_counter()
    rows, summary = run(args.rows)
    digest = report.checksum(rows, summary)
    elapsed = time.perf_counter() - started
    if args.summary:
        print(json.dumps(summary, indent=2))
    print(f"rows={len(rows)} checksum={digest[:16]} elapsed={elapsed:.2f}s")


if __name__ == "__main__":
    main()
