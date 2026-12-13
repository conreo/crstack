"""Stage 4: write deduplicated rows to the warehouse file."""
import csv

COLUMNS = ("user_id", "event_id", "event", "ts", "source", "plan", "region")


def load(records, out_path):
    rows = {}
    for rec in records:
        if rec.get("user_id") is None:
            continue
        row = {k: v for k, v in rec.items() if v != ""}  # blank columns are stored as NULL
        rows[(row["user_id"], row["event_id"])] = row
    with open(out_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, restval="")
        writer.writeheader()
        for key in sorted(rows):
            writer.writerow(rows[key])
    return len(rows)
