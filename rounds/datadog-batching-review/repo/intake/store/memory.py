"""A store that lives in memory, for development and tests."""
import json
import time

from .errors import StoreUnavailable


class MemoryTransport:
    def __init__(self, delay=0.0):
        self.delay = delay               # seconds each request takes
        self.rows = []
        self.requests = 0
        self.down = False
        self.reject_once = set()         # messages turned away the next time they arrive

    def send(self, body):
        self.requests += 1
        time.sleep(self.delay)
        if self.down:
            raise StoreUnavailable("store is down")
        rejected = []
        for record in json.loads(body)["records"]:
            if record["message"] in self.reject_once:
                self.reject_once.discard(record["message"])
                rejected.append(record["id"])
            else:
                self.rows.append(record)
        return rejected
