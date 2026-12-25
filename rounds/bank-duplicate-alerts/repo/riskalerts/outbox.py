"""Alerts on their way out. Anything that fails waits here and is tried again."""
from datetime import timedelta

from .models import Entry

MAX_ATTEMPTS = 5
FIRST_WAIT = timedelta(seconds=30)


class Outbox:
    def __init__(self, clock):
        self._clock = clock
        self._entries = []

    def put(self, alert, channels):
        entry = Entry(alert=alert, channels=tuple(channels), next_try_at=self._clock.now())
        self._entries.append(entry)
        return entry

    def due(self):
        now = self._clock.now()
        return [e for e in self._entries if e.state == "waiting" and e.next_try_at <= now]

    def sent(self, entry):
        entry.state = "sent"

    def failed(self, entry, error):
        """Wait longer each time: 30 seconds, then 1 minute, 2, 4. Then give up and leave it for a person."""
        entry.attempts += 1
        entry.errors.append(str(error))
        if entry.attempts >= MAX_ATTEMPTS:
            entry.state = "gave_up"
        else:
            entry.next_try_at = self._clock.now() + FIRST_WAIT * 2 ** (entry.attempts - 1)

    def count(self, state):
        return sum(e.state == state for e in self._entries)
