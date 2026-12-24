import time


class Clock:
    def now(self):
        """Seconds, for measuring how long things take. Never goes backwards."""
        return time.monotonic()


class ManualClock(Clock):
    """For tests."""

    def __init__(self):
        self.at = 0.0

    def now(self):
        return self.at

    def advance(self, seconds):
        self.at += seconds
