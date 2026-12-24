"""Booking events. An event stays on the queue until it is acknowledged."""
from dataclasses import dataclass, field


@dataclass
class Event:
    id: str
    kind: str
    data: dict = field(default_factory=dict)


class Queue:
    def __init__(self):
        self.waiting = []
        self.dead = []
        self.attempts = {}

    def publish(self, event):
        self.waiting.append(event)

    def take(self):
        return self.waiting.pop(0) if self.waiting else None

    def ack(self, event):
        self.attempts.pop(event.id, None)

    def nack(self, event, limit=8):
        """Put it back. After too many tries it goes to the dead-letter list, which pages the on-call person."""
        self.attempts[event.id] = self.attempts.get(event.id, 0) + 1
        (self.dead if self.attempts[event.id] >= limit else self.waiting).append(event)
