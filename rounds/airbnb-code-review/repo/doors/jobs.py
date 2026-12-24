"""Run once a night."""
import logging

from store.client import Consistency

from . import config, keys

log = logging.getLogger("doors.jobs")


def remove_expired(client, clock):
    """Delete codes long past their stay. A code this old is refused anyway, so a slow node does no harm."""
    removed = 0
    for key, row in client.scan("code/", consistency=Consistency.ONE):
        if row.value["ends_at"] + config.KEEP_EXPIRED < clock.now():
            _, lock_id, digits = key.split("/")
            client.delete(keys.booking_entry(row.value["booking_id"], lock_id, digits), retries=2)
            client.delete(key, retries=2)
            removed += 1
    log.info("removed %d expired codes", removed)
    return removed
