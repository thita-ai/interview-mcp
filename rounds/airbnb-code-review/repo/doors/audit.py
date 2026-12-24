"""The history of each door, shown to hosts."""
import uuid

from store.client import Consistency

from . import config, keys


class Audit:
    def __init__(self, client, clock):
        self.client = client
        self.clock = clock

    def record(self, lock_id, event, booking_id=None):
        at = self.clock.now()
        entry = {"at": at, "lock_id": lock_id, "event": event, "booking_id": booking_id}
        # Hosts read this history.
        self.client.put(keys.audit(lock_id, at, uuid.uuid4().hex), entry, consistency=Consistency.ALL,
                        retries=config.STORE_RETRIES)

    def history(self, lock_id, limit=50):
        rows = self.client.scan(f"audit/{lock_id}/", consistency=Consistency.ONE)
        return [row.value for _, row in rows][-limit:]
