"""An in-process stand-in for the three-node store, close enough to the real one for development and tests.

A write is applied to as many nodes as its consistency level needs before it returns. The other nodes get it
later, from the backlog. A node that is down gets its backlog when it comes back.
"""
import copy
import random

from .errors import StoreTimeout, Unavailable


class Node:
    def __init__(self, name):
        self.name = name
        self.up = True
        self.data = {}                      # key -> (stamp, value); value None means deleted

    def apply(self, key, stamp, value):
        if key not in self.data or stamp >= self.data[key][0]:
            self.data[key] = (stamp, copy.deepcopy(value))


class Cluster:
    def __init__(self, size=3, pick=None):
        self.nodes = [Node(f"node-{n}") for n in range(1, size + 1)]
        self.pick = pick or random.sample   # which nodes answer a read
        self.backlog = []                   # (node, key, stamp, value)
        self.counters = {}                  # key -> (count, expires_at)
        self.lose_replies = 0               # apply the next n writes, then time out
        self.drop_requests = 0              # time out the next n requests without doing anything
        self._stamp = 0

    def next_stamp(self):
        self._stamp += 1
        return self._stamp

    def _live(self, needed):
        live = [n for n in self.nodes if n.up]
        if len(live) < needed:
            raise Unavailable(f"{len(live)} of {len(self.nodes)} nodes are up, {needed} needed")
        return live

    def _request(self):
        if self.drop_requests:
            self.drop_requests -= 1
            raise StoreTimeout("no answer from the store")

    def _reply(self):
        if self.lose_replies:
            self.lose_replies -= 1
            raise StoreTimeout("no answer from the store")

    def write(self, key, stamp, value, needed):
        self._request()
        live = self._live(needed)
        for node in live[:needed]:
            node.apply(key, stamp, value)
        for node in self.nodes:
            if node not in live[:needed]:
                self.backlog.append((node, key, stamp, copy.deepcopy(value)))
        self._reply()

    def read(self, key, needed):
        """The newest (stamp, value) among the nodes asked, or None."""
        self._request()
        answers = [n.data[key] for n in self.pick(self._live(needed), needed) if key in n.data]
        return copy.deepcopy(max(answers, key=lambda a: a[0])) if answers else None

    def keys(self, prefix, needed):
        self._request()
        return sorted({k for n in self.pick(self._live(needed), needed) for k in n.data if k.startswith(prefix)})

    def add(self, key, now, ttl):
        self._request()
        self._live(len(self.nodes) // 2 + 1)
        count, expires = self.counters.get(key, (0, 0))
        if now >= expires:
            count, expires = 0, now + ttl
        self.counters[key] = (count + 1, expires)
        self._reply()
        return count + 1

    def count(self, key, now):
        self._request()
        count, expires = self.counters.get(key, (0, 0))
        return count if now < expires else 0

    def catch_up(self):
        """Deliver the backlog to every node that is up."""
        waiting = []
        for node, key, stamp, value in self.backlog:
            if node.up:
                node.apply(key, stamp, value)
            else:
                waiting.append((node, key, stamp, value))
        self.backlog = waiting
