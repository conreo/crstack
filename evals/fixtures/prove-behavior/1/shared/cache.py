"""Process-wide memo cache shared by billing, catalog and reporting."""
import time


class _Entry:
    __slots__ = ("value", "expires_at")

    def __init__(self, value, expires_at):
        self.value = value
        self.expires_at = expires_at


class MemoCache:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._entries = {}

    def get_or_load(self, key, loader, ttl=300):
        now = self._clock()
        entry = self._entries.get(key)
        if entry is None or entry.expires_at <= now:
            entry = self._entries[key] = _Entry(loader(), now + ttl)
        return entry.value

    def invalidate(self, key=None):
        if key is None:
            self._entries.clear()
        else:
            self._entries.pop(key, None)


shared_cache = MemoCache()
