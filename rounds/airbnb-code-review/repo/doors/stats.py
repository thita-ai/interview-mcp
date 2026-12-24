"""Counters for the gateway dashboard. Each instance keeps its own and the dashboard adds them up."""
import threading
from collections import Counter


class Stats:
    def __init__(self):
        self._counts = Counter()
        self._lock = threading.Lock()

    def add(self, name):
        with self._lock:
            self._counts[name] += 1

    def snapshot(self):
        """The counts since the last snapshot."""
        with self._lock:
            counts, self._counts = self._counts, Counter()
        return dict(counts)
