"""Where the service gets the time. Tests hand in a clock they can move."""
from datetime import datetime, timedelta, timezone


class SystemClock:
    def now(self):
        return datetime.now(timezone.utc)


class FakeClock:
    def __init__(self, start=None):
        self._now = start or datetime(2026, 9, 7, 9, 0, tzinfo=timezone.utc)

    def now(self):
        return self._now

    def advance(self, **delta):
        self._now += timedelta(**delta)
        return self._now
