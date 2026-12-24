"""Door codes: creating them, checking them and taking them away."""
import logging
import secrets

from store.client import Consistency
from store.errors import StoreError

from . import config, keys

log = logging.getLogger("doors.codes")


class CodeError(Exception):
    pass


class Codes:
    def __init__(self, client, clock, rng=None):
        self.client = client
        self.clock = clock
        self.rng = rng or secrets.SystemRandom()
        self._seen = {}                     # key -> (value, looked up at)

    def issue(self, booking_id, lock_id, starts_at, ends_at):
        if not starts_at < ends_at <= starts_at + config.MAX_STAY:
            raise CodeError("a stay must end after it starts and last at most 90 days")
        value = {"booking_id": booking_id, "lock_id": lock_id, "starts_at": starts_at, "ends_at": ends_at, "status": "active"}
        for _ in range(20):
            digits = "".join(self.rng.choice("0123456789") for _ in range(config.CODE_DIGITS))
            if self.client.put_if_absent(keys.code(lock_id, digits), value):
                self.client.put(keys.booking_entry(booking_id, lock_id, digits), {"lock_id": lock_id, "digits": digits})
                log.info("code issued booking=%s lock=%s", booking_id, lock_id)
                return digits
        raise CodeError("no free code for this lock")

    def _lookup(self, key):
        """The code's row for the door check."""
        now = self.clock.now()
        seen = self._seen.get(key)
        if seen and now - seen[1] < config.CHECK_CACHE_SECONDS:
            return seen[0]
        row = self.client.get(key, consistency=Consistency.ONE, retries=config.STORE_RETRIES)
        if row is None:
            return None
        self._seen[key] = (row.value, now)
        return row.value

    def check(self, lock_id, digits):
        """True if this code opens this lock right now."""
        value = self._lookup(keys.code(lock_id, digits))
        now = self.clock.now()
        opens = (value is not None and value["status"] == "active"
                 and value["starts_at"] <= now <= value["ends_at"] + config.CHECKOUT_GRACE)
        if not opens:
            log.info("refused lock=%s code=%s", lock_id, digits)
        return opens

    def codes_for(self, booking_id):
        """The (lock_id, digits) pairs of a booking."""
        entries = self.client.scan(keys.booking(booking_id))
        return [(row.value["lock_id"], row.value["digits"]) for _, row in entries]

    def details(self, lock_id, digits, consistency=Consistency.QUORUM):
        row = self.client.get(keys.code(lock_id, digits), consistency=consistency)
        return row.value if row else None

    def cancel(self, lock_id, digits):
        key = keys.code(lock_id, digits)
        row = self.client.get(key)
        if row is None:
            return False
        self.client.put(key, {**row.value, "status": "cancelled"}, retries=config.STORE_RETRIES)
        self._seen.pop(key, None)
        log.info("code cancelled booking=%s lock=%s", row.value["booking_id"], lock_id)
        return True

    def cancel_booking(self, booking_id):
        """Cancel every code of a booking. Returns how many were cancelled."""
        cancelled = 0
        for lock_id, digits in self.codes_for(booking_id):
            try:
                cancelled += self.cancel(lock_id, digits)
            except StoreError:
                # Codes are cancelled one at a time.
                log.exception("could not cancel a code booking=%s lock=%s", booking_id, lock_id)
        return cancelled

    def extend_stay(self, booking_id, ends_at):
        """Move the end of every active code of a booking. Returns how many were moved."""
        moved = 0
        for lock_id, digits in self.codes_for(booking_id):
            key = keys.code(lock_id, digits)
            row = self.client.get(key, consistency=Consistency.QUORUM, retries=config.STORE_RETRIES)
            if row is None or row.value["status"] != "active":
                continue
            self.client.put(key, {**row.value, "ends_at": ends_at}, retries=config.STORE_RETRIES)
            self._seen.pop(key, None)
            moved += 1
        return moved
