"""What we have seen on each account lately. Some rules need more than the event in front of them."""
from collections import defaultdict
from datetime import timedelta

KEEP = timedelta(days=2)


class History:
    def __init__(self):
        self._events = defaultdict(list)

    def add(self, event):
        """Remember an event. Returns False for one we already hold."""
        seen = self._events[event.customer_id]
        if any(old.txn_id == event.txn_id for old in seen):
            return False
        seen.append(event)
        newest = max(e.occurred_at for e in seen)
        self._events[event.customer_id] = [e for e in seen if newest - e.occurred_at <= KEEP]
        return True

    def between(self, customer_id, start, end):
        return [e for e in self._events.get(customer_id, ()) if start <= e.occurred_at <= end]
