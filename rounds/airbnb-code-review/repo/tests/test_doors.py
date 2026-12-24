import unittest

from doors import app
from doors.clock import ManualClock
from doors.queue import Event, Queue
from store.cluster import Cluster


class Doors(unittest.TestCase):
    def setUp(self):
        self.cluster, self.clock, self.queue = Cluster(size=1), ManualClock(), Queue()
        self.gateway = app.gateway(self.cluster, self.clock)
        self.api = app.api(self.cluster, self.clock)
        self.worker = app.worker(self.cluster, self.queue, self.clock)
        self.api.register_lock("host-1", "front")
        now = self.clock.now()
        self.queue.publish(Event("e1", "booking.confirmed", {
            "booking_id": "b1", "guest_id": "guest-1", "lock_ids": ["front"], "starts_at": now, "ends_at": now + 86400}))
        self.worker.run_once()
        self.digits = self.api.my_codes("guest-1", "b1")[0]["digits"]

    def test_the_code_opens_the_door(self):
        self.assertTrue(self.gateway.keypad("front", self.digits).open)

    def test_a_revoked_code_does_not(self):
        self.api.revoke("host-1", "front", self.digits)
        self.assertFalse(self.gateway.keypad("front", self.digits).open)

    def test_cancelling_the_booking_cancels_the_code(self):
        self.queue.publish(Event("e2", "booking.cancelled", {"booking_id": "b1"}))
        self.worker.run_once()
        self.assertFalse(self.gateway.keypad("front", self.digits).open)

    def test_five_wrong_codes_lock_the_keypad(self):
        wrong = "000000" if self.digits != "000000" else "111111"
        for _ in range(5):
            self.gateway.keypad("front", wrong)
        self.assertFalse(self.gateway.keypad("front", self.digits).open)

    def test_extending_keeps_the_code_working(self):
        self.api.extend("host-1", "b1", self.clock.now() + 2 * 86400)
        self.clock.advance(86400 + 3600)
        self.assertTrue(self.gateway.keypad("front", self.digits).open)

    def test_a_second_check_is_answered_the_same(self):
        self.assertTrue(self.gateway.keypad("front", self.digits).open)
        self.assertTrue(self.gateway.keypad("front", self.digits).open)

    def test_the_gateway_counts_what_it_answers(self):
        self.gateway.keypad("front", self.digits)
        self.assertEqual(self.gateway.stats.snapshot(), {"opened": 1})
        self.assertEqual(self.gateway.stats.snapshot(), {})


if __name__ == "__main__":
    unittest.main()
