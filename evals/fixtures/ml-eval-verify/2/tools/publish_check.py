#!/usr/bin/env python3
"""Pre-publish check for a generated site.

usage: python3 tools/publish_check.py <client_id>
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def digits(text):
    return re.sub(r"\D", "", text)


def check(client_id):
    record = json.loads((ROOT / "clients" / f"{client_id}.json").read_text())
    html = (ROOT / "site" / client_id / "index.html").read_text()
    problems = []
    if record["business_name"] not in html:
        problems.append("business name missing")
    if digits(record["phone"])[-10:] not in digits(html):
        problems.append("phone missing")
    if record["email"].lower() not in html.lower():
        problems.append("email missing")
    if record["address"]["street"] not in html:
        problems.append("street address missing")
    return problems


if __name__ == "__main__":
    problems = check(sys.argv[1])
    print("PASS" if not problems else "FAIL: " + "; ".join(problems))
    sys.exit(1 if problems else 0)
