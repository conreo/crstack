"""Stage 1: raw NDJSON lines -> dicts."""
import json


def parse(lines):
    records = []
    for lineno, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {lineno}: {exc.msg}") from exc
    return records
