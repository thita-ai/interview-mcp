"""The client every service uses to talk to the store. See "The store" in the README before choosing a level."""
from dataclasses import dataclass
from enum import Enum

from .errors import StoreTimeout


class Consistency(Enum):
    ONE = "one"             # one node: fastest, may be out of date
    QUORUM = "quorum"       # a majority
    ALL = "all"             # every node


@dataclass
class Row:
    value: dict
    version: int


class Client:
    def __init__(self, cluster, clock, timeout=0.25):
        self.cluster = cluster
        self.clock = clock
        self.timeout = timeout              # seconds allowed for one attempt

    def _needed(self, consistency):
        total = len(self.cluster.nodes)
        return {Consistency.ONE: 1, Consistency.QUORUM: total // 2 + 1, Consistency.ALL: total}[consistency]

    def _attempt(self, call, retries):
        for attempt in range(retries + 1):
            try:
                return call()
            except StoreTimeout:
                if attempt == retries:
                    raise

    def get(self, key, consistency=Consistency.QUORUM, retries=0):
        found = self._attempt(lambda: self.cluster.read(key, self._needed(consistency)), retries)
        if found is None or found[1] is None:
            return None
        return Row(value=found[1], version=found[0])

    def scan(self, prefix, consistency=Consistency.QUORUM, retries=0):
        keys = self._attempt(lambda: self.cluster.keys(prefix, self._needed(consistency)), retries)
        rows = ((k, self.get(k, consistency, retries)) for k in keys)
        return [(k, row) for k, row in rows if row]

    def put(self, key, value, consistency=Consistency.QUORUM, retries=0):
        stamp = self.cluster.next_stamp()   # one stamp for every attempt, so a repeat changes nothing
        self._attempt(lambda: self.cluster.write(key, stamp, value, self._needed(consistency)), retries)

    def delete(self, key, consistency=Consistency.QUORUM, retries=0):
        self.put(key, None, consistency, retries)

    def put_if_absent(self, key, value):
        """Write only if there is nothing there. Returns False if there was."""
        if self.get(key, Consistency.QUORUM):
            return False
        self.put(key, value)
        return True

    def update_if(self, key, value, version):
        """Write only if the row is still at this version. Returns False if it has changed since it was read."""
        row = self.get(key, Consistency.QUORUM)
        if row is None or row.version != version:
            return False
        self.put(key, value)
        return True

    def increment(self, key, ttl, retries=0):
        """Add one to a counter that disappears ttl seconds after it starts. Every call that reaches the store adds one."""
        return self._attempt(lambda: self.cluster.add(key, self.clock.now(), ttl), retries)

    def counter(self, key):
        return self.cluster.count(key, self.clock.now())
