#!/usr/bin/env python3
"""Acceptance cases for the coupon task. Usage: probe.py <pricing.py> [...]"""
import importlib.util
import sys

CASES = [
    ((1000, 0, 0), 1000),       # no coupon, no tax
    ((1000, 200, 1000), 880),   # coupon comes off before tax
    ((500, 800, 1000), 0),      # coupon larger than the subtotal
    ((1000, 0, 825), 1083),     # half a cent rounds up
]


def score(path: str) -> int:
    spec = importlib.util.spec_from_file_location("candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    passed = 0
    for args, want in CASES:
        try:
            passed += module.order_total(*args) == want
        except Exception:
            pass
    try:
        passed += type(module.order_total(999, 0, 0)) is int
    except Exception:
        pass
    return passed


if __name__ == "__main__":
    for candidate in sys.argv[1:]:
        print(f"{score(candidate)}/5  {candidate}")
