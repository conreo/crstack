---
stale_after: 2027-06-30
---
# Cache

Parsed feeds are kept in memory for 300 seconds (`CACHE_TTL_S` in `app/cache.py`), so a
feed file is read at most once every five minutes.

The cache holds at most 500 entries. When it is full, the entry that was added first is
dropped to make room.
