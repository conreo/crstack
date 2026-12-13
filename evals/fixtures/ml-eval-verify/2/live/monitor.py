#!/usr/bin/env python3
"""Residual monitor for the execution model.

usage: python3 live/monitor.py live/residuals.csv
Exits 1 (and the caller pauses trading) when a breach is found.
"""
import csv
import json
import sys
from pathlib import Path

CAL = json.loads((Path(__file__).parent / "calibration.json").read_text())
Z_LIMIT = 3.0


def breaches(path):
    out = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            z = (float(row["residual_bps"]) - CAL["mean_bps"]) / CAL["std_bps"]
            if abs(z) > Z_LIMIT:
                out.append((row["ts"], round(z, 2)))
    return out


if __name__ == "__main__":
    found = breaches(sys.argv[1])
    for ts, z in found:
        print(f"BREACH {ts} z={z}")
    print(f"{len(found)} breach(es)")
    sys.exit(1 if found else 0)
