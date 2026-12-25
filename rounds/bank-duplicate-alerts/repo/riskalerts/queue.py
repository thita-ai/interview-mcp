"""Our end of the bank's message queue. In production this talks to the broker; this one holds messages in memory."""
from collections import deque


class MessageQueue:
    def __init__(self):
        self._waiting = deque()
        self._in_flight = {}
        self.acknowledged = []

    def publish(self, message):
        self._waiting.append(dict(message))

    def pull(self, limit=100):
        out = []
        while self._waiting and len(out) < limit:
            message = self._waiting.popleft()
            self._in_flight[message.get("message_id")] = message
            out.append(message)
        return out

    def ack(self, message_id):
        """Tell the broker we are done with a message, so it stops holding it for us."""
        if self._in_flight.pop(message_id, None) is not None:
            self.acknowledged.append(message_id)

    @property
    def unacknowledged(self):
        return len(self._in_flight)
