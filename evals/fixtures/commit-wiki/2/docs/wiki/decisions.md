---
stale_after: 2027-01-31
---
# Decisions

- We use `argparse` from the standard library. No third-party command-line framework.
- The output format flag is currently `--format`, with `json` and `text`.
- Feeds are cached in the process only. Nothing is written to disk.
