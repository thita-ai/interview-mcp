"""Counters and gauges, scraped from /metrics every 15 seconds.

Every distinct combination of labels is its own series, kept in memory and exported for the life of the process.
"""
import threading


class Metrics:
    def __init__(self):
        self._lock = threading.Lock()
        self._counters = {}
        self._gauges = {}

    @staticmethod
    def _series(name, labels):
        return (name, tuple(sorted(labels.items())))

    def incr(self, name, amount=1, **labels):
        key = self._series(name, labels)
        with self._lock:
            self._counters[key] = self._counters.get(key, 0) + amount

    def gauge(self, name, value, **labels):
        with self._lock:
            self._gauges[self._series(name, labels)] = value

    def value(self, name, **labels):
        """The total of a counter or gauge over every series that has these labels."""
        with self._lock:
            found = [v for store in (self._counters, self._gauges) for (n, have), v in store.items()
                     if n == name and set(labels.items()) <= set(have)]
        return sum(found)

    def series_count(self):
        with self._lock:
            return len(self._counters) + len(self._gauges)

    def render(self):
        with self._lock:
            rows = list(self._counters.items()) + list(self._gauges.items())
        lines = []
        for (name, labels), value in sorted(rows):
            tags = ",".join(f'{k}="{v}"' for k, v in labels)
            lines.append(f"{name}{{{tags}}} {value}" if tags else f"{name} {value}")
        return "\n".join(lines) + "\n"
