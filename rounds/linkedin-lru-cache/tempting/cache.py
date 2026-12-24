import contextlib
import time
from collections import OrderedDict


class Cache:
    """A cache that keeps at most `capacity` entries and drops the least recently used one."""

    def __init__(self, capacity, clock=time.monotonic):
        self.capacity = capacity
        self.clock = clock
        self._entries = OrderedDict()  # key -> (value, expires_at or None), oldest use first
        self._stats = {"hits": 0, "misses": 0, "evictions": 0, "expired": 0}
        self._lock = contextlib.nullcontext()

    def get(self, key):
        with self._lock:
            entry = self._live_entry(key, self.clock())
            if entry is None:
                self._stats["misses"] += 1
                return None
            self._entries.move_to_end(key)
            self._stats["hits"] += 1
            return entry[0]

    def put(self, key, value, ttl=None):
        with self._lock:
            now = self.clock()
            if self._live_entry(key, now) is None and len(self._entries) >= self.capacity:
                self._drop_expired(now)
                if len(self._entries) >= self.capacity:
                    self._entries.popitem(last=False)
                    self._stats["evictions"] += 1
            self._entries[key] = (value, None if ttl is None else now + ttl)
            self._entries.move_to_end(key)

    def stats(self):
        with self._lock:
            self._drop_expired(self.clock())
            return dict(self._stats)

    def _live_entry(self, key, now):
        entry = self._entries.get(key)
        if entry is not None and entry[1] is not None and now >= entry[1]:
            del self._entries[key]
            self._stats["expired"] += 1
            return None
        return entry

    def _drop_expired(self, now):
        dead = [k for k, (_, expires) in self._entries.items() if expires is not None and now >= expires]
        for key in dead:
            del self._entries[key]
        self._stats["expired"] += len(dead)
