"""Where the scheduler gets the time from."""
from datetime import datetime, timedelta, timezone


class SystemClock:
    def now(self):
        return datetime.now(timezone.utc)


class FakeClock:
    """A clock that moves only when told to."""

    def __init__(self, start):
        if start.tzinfo is None:
            raise ValueError("the clock needs a timezone-aware time")
        self._now = start.astimezone(timezone.utc)

    def now(self):
        return self._now

    def advance(self, amount):
        if amount < timedelta(0):
            raise ValueError("time only goes forward")
        self._now += amount
