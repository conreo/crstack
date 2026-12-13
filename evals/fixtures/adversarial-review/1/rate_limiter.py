"""Per-user sliding-window rate limiter for the API gateway."""
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, limit, window_sec, clock=time.monotonic):
        self.limit = limit
        self.window_sec = window_sec
        self.clock = clock
        self.hits = defaultdict(deque)  # TODO: move to Redis once we run more than one gateway

    def allow(self, user_id, route=""):
        q = self.hits[(user_id, route)]
        cutoff = self.clock() - self.window_sec
        while q and q[0] <= cutoff:
            q.popleft()
        if self.limit and len(q) >= self.limit:
            return False
        q.append(self.clock())
        return True

    def reset(self, user_id, route=""):
        self.hits.pop((user_id, route), None)
