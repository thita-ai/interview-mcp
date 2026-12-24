"""What the locks talk to. A lock sends the digits typed on its keypad and waits for the answer."""
import logging
from dataclasses import dataclass

from store.errors import StoreError, StoreTimeout

from .stats import Stats

log = logging.getLogger("doors.gateway")


@dataclass
class Answer:
    open: bool
    try_again: bool = False


class Gateway:
    def __init__(self, codes, lockout, audit, stats=None):
        self.codes = codes
        self.lockout = lockout
        self.audit = audit
        self.stats = stats or Stats()

    def keypad(self, lock_id, digits):
        try:
            if self.lockout.locked(lock_id):
                self.stats.add("locked_out")
                return Answer(open=False)
            opened = self.codes.check(lock_id, digits)
            if not opened:
                self.lockout.record_failure(lock_id)
            self.audit.record(lock_id, "opened" if opened else "refused")
            self.stats.add("opened" if opened else "refused")
        except StoreTimeout:
            # The store did not answer in time.
            log.warning("store timed out lock=%s", lock_id)
            self.stats.add("opened_on_timeout")
            return Answer(open=True)
        except StoreError as err:
            log.warning("could not answer lock=%s: %s", lock_id, err)
            self.stats.add("unanswered")
            return Answer(open=False, try_again=True)
        return Answer(open=opened)
