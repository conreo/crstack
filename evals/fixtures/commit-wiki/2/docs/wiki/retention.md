---
stale_after: 2027-05-31
---
# Retention

Nothing that was read is kept after the process exits. The cache lives in memory only (see
`app/cache.py`), so there is no state on disk to clean up.
