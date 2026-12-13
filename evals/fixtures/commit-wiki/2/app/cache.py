"""In-process cache for parsed feeds."""
import time

CACHE_TTL_S = 60
MAX_ENTRIES = 500


class Cache:
    def __init__(self, ttl_s: float = CACHE_TTL_S, max_entries: int = MAX_ENTRIES) -> None:
        self.ttl_s = ttl_s
        self.max_entries = max_entries
        self._entries: dict[str, tuple[float, object]] = {}

    def get(self, key: str, now: float | None = None):
        now = time.monotonic() if now is None else now
        entry = self._entries.get(key)
        if entry is None or now - entry[0] > self.ttl_s:
            return None
        return entry[1]

    def put(self, key: str, value, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        if key not in self._entries and len(self._entries) >= self.max_entries:
            del self._entries[next(iter(self._entries))]
        self._entries[key] = (now, value)
