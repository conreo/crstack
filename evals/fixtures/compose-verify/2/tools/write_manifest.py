#!/usr/bin/env python3
"""Record (or verify) what went into dist/daily_report.json."""
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "dist" / "daily_report.json"
MANIFEST = ROOT / "dist" / "manifest.json"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def current():
    config = json.loads((ROOT / "config" / "limits.json").read_text())
    return {
        "artifact": "dist/daily_report.json",
        "artifact_sha256": sha(REPORT.read_bytes()),
        "config_sha256": sha(json.dumps(config).encode()),
        "builder": "tools/build_report.py",
    }


def write():
    manifest = current()
    manifest["built_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {MANIFEST.relative_to(ROOT)}")


def verify():
    recorded = json.loads(MANIFEST.read_text())
    now = current()
    bad = [k for k in now if recorded.get(k) != now[k]]
    print("manifest OK" if not bad else f"manifest MISMATCH: {', '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(verify() if sys.argv[1:] == ["verify"] else write())
