"""Requests from the guest app and the host dashboard. The web layer has already signed the user in."""
from store.client import Consistency

from . import keys


class Forbidden(Exception):
    pass


class NotFound(Exception):
    pass


class Api:
    def __init__(self, client, codes, audit):
        self.client = client
        self.codes = codes
        self.audit = audit

    def _require_host(self, user_id, lock_id):
        row = self.client.get(keys.lock(lock_id))
        if row is None:
            raise NotFound("no such lock")
        if row.value["host_id"] != user_id:
            raise Forbidden("not your lock")

    def _require_guest(self, user_id, booking_id):
        row = self.client.get(f"guest/{booking_id}")
        if row is None or row.value["user_id"] != user_id:
            raise Forbidden("not your booking")

    def register_lock(self, host_id, lock_id):
        if not self.client.put_if_absent(keys.lock(lock_id), {"host_id": host_id}):
            raise Forbidden("that lock belongs to somebody")

    def my_codes(self, user_id, booking_id):
        """The screen in the guest app."""
        self._require_guest(user_id, booking_id)
        found = []
        for lock_id, digits in self.codes.codes_for(booking_id):
            value = self.codes.details(lock_id, digits, consistency=Consistency.ONE)
            if value and value["status"] == "active":
                found.append({"lock_id": lock_id, "digits": digits, "ends_at": value["ends_at"]})
        return found

    def revoke(self, host_id, lock_id, digits):
        self._require_host(host_id, lock_id)
        if not self.codes.cancel(lock_id, digits):
            raise NotFound("no such code")
        self.audit.record(lock_id, "revoked")
        return {"ok": True}

    def extend(self, user_id, booking_id, ends_at):
        """A later checkout."""
        codes = self.codes.codes_for(booking_id)
        if not codes:
            raise NotFound("no such booking")
        moved = self.codes.extend_stay(booking_id, ends_at)
        for lock_id, _ in codes:
            self.audit.record(lock_id, "extended", booking_id)
        return {"ok": True, "codes": moved}

    def history(self, host_id, lock_id):
        self._require_host(host_id, lock_id)
        return self.audit.history(lock_id)
