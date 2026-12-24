"""Turns booking events into door codes."""
import logging

log = logging.getLogger("doors.worker")


class Worker:
    def __init__(self, queue, codes, client):
        self.queue = queue
        self.codes = codes
        self.client = client

    def handle(self, event):
        data = event.data
        if event.kind == "booking.confirmed":
            booking_id = data["booking_id"]
            self.client.put(f"guest/{booking_id}", {"user_id": data["guest_id"]})
            if not self.codes.codes_for(booking_id):
                for lock_id in data["lock_ids"]:
                    self.codes.issue(booking_id, lock_id, data["starts_at"], data["ends_at"])
        elif event.kind == "booking.cancelled":
            self.codes.cancel_booking(data["booking_id"])

    def run_once(self):
        event = self.queue.take()
        if event is None:
            return False
        try:
            self.handle(event)
        except Exception:
            log.exception("event %s failed", event.id)
            self.queue.nack(event)
        else:
            self.queue.ack(event)
        return True
