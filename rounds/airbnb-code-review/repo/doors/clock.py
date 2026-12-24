import time


class Clock:
    def now(self):
        return time.time()


class ManualClock(Clock):
    """For tests."""

    def __init__(self, at=1_800_000_000):
        self.at = at

    def now(self):
        return self.at

    def advance(self, seconds):
        self.at += seconds
