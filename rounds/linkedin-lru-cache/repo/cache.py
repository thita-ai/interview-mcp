import time


class Cache:
    """A cache that keeps at most `capacity` entries and drops the least recently used one."""

    def __init__(self, capacity, clock=time.monotonic):
        self.capacity = capacity
        self.clock = clock  # call self.clock() for the time, in seconds

    def get(self, key):
        """Return the value stored under `key`, or None if there isn't one."""
        raise NotImplementedError

    def put(self, key, value, ttl=None):
        """Store `value` under `key`."""
        raise NotImplementedError
