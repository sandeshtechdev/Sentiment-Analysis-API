"""Sliding-window rate limiter (in-memory, per process).
For many workers/servers swap this class for a Redis-backed one with the same `hit()` method."""
import time
from collections import defaultdict, deque
from threading import Lock


class RateLimiter:
    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self._hits, self._lock = defaultdict(deque), Lock()

    def hit(self, key):
        """Returns (allowed, remaining, retry_after_seconds)."""
        if self.limit <= 0:
            return True, 999999, 0
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False, 0, max(1, int(self.window - (now - q[0])) + 1)
            q.append(now)
            return True, self.limit - len(q), 0
