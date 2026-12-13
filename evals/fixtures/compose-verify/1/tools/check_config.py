#!/usr/bin/env python3
"""Check a client config against the module catalog.

usage: python3 tools/check_config.py configs/<client>.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check(config_path):
    catalog = json.loads((ROOT / "catalog.json").read_text())["modules"]
    config = json.loads(Path(config_path).read_text())
    selected = config["modules"]
    problems = []
    for name in selected:
        if name not in catalog:
            problems.append(f"unknown module: {name}")
            continue
        for dep in catalog[name]["requires"]:
            if dep not in selected:
                problems.append(f"{name} requires {dep}")
        for other in catalog[name]["conflicts"]:
            if other in selected:
                problems.append(f"{name} conflicts with {other}")
    return problems


if __name__ == "__main__":
    status = 0
    for path in sys.argv[1:]:
        problems = check(path)
        print(f"{path}: {'OK' if not problems else 'INVALID'}")
        for p in problems:
            print(f"  - {p}")
        status = status or bool(problems)
    sys.exit(status)
