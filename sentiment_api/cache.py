"""Thread-safe LRU cache with hit/miss counters."""
from collections import OrderedDict
from threading import Lock


class LRUCache:
    def __init__(self, size=1024):
        self.size, self._d, self._lock = size, OrderedDict(), Lock()
        self.hits = self.misses = 0

    def get(self, key):
        with self._lock:
            if key in self._d:
                self._d.move_to_end(key)
                self.hits += 1
                return self._d[key]
            self.misses += 1
            return None

    def set(self, key, value):
        with self._lock:
            self._d[key] = value
            self._d.move_to_end(key)
            while len(self._d) > self.size:
                self._d.popitem(last=False)

    def stats(self):
        with self._lock:
            total = self.hits + self.misses
            return {"size": len(self._d), "max_size": self.size, "hits": self.hits,
                    "misses": self.misses, "hit_rate": round(self.hits / total, 3) if total else 0.0}
