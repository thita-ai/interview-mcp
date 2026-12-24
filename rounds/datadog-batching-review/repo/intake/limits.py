"""A token bucket per API key."""


class RateLimiter:
    def __init__(self, per_second, clock):
        self.per_second = per_second
        self.clock = clock
        self._buckets = {}                   # key -> (tokens, last filled)

    def allow(self, key):
        now = self.clock.now()
        tokens, last = self._buckets.get(key, (self.per_second, now))
        tokens = min(self.per_second, tokens + (now - last) * self.per_second)
        if tokens < 1:
            self._buckets[key] = (tokens, now)
            return False
        self._buckets[key] = (tokens - 1, now)
        return True
