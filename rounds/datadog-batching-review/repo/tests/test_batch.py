import unittest

from intake.config import Config
from intake.processors.batch import check_settings
from intake.store.errors import StoreUnavailable
from tests.support import post, service


class Batching(unittest.TestCase):
    def make(self, **settings):
        server, processor, store, clock = service(**settings)
        self.addCleanup(processor.close)
        return server, processor, store, clock

    def test_a_full_batch_is_one_request(self):
        server, processor, store, _ = self.make(batch_max_records=5)
        for n in range(5):
            self.assertEqual(post(server, f"line {n}").status, 202)
        processor.flush()
        self.assertEqual(store.requests, 1)
        self.assertEqual(len(store.rows), 5)

    def test_a_part_filled_batch_waits(self):
        server, processor, store, _ = self.make()
        post(server)
        self.assertEqual(store.requests, 0)

    def test_an_old_batch_is_sent(self):
        server, processor, store, clock = self.make()
        post(server, "first")
        clock.advance(3)
        post(server, "second")
        processor._batches.join()
        self.assertEqual(len(store.rows), 2)

    def test_large_messages_are_split(self):
        server, processor, store, _ = self.make(batch_max_bytes=250)
        for _ in range(4):
            post(server, "x" * 100)
        processor.flush()
        self.assertEqual(store.requests, 2)
        self.assertEqual(len(store.rows), 4)

    def test_a_turned_away_record_is_sent_again(self):
        server, processor, store, _ = self.make(batch_max_records=3)
        store.reject_once = {"second"}
        for message in ("first", "second", "third"):
            post(server, message)
        processor.flush()
        self.assertIn("second", [row["message"] for row in store.rows])

    def test_stored_records_are_counted(self):
        server, processor, store, _ = self.make()
        post(server)
        post(server, key="k-globex")
        processor.flush()
        self.assertEqual(server.metrics.value("intake_records_stored_total"), 2)
        self.assertEqual(server.metrics.value("intake_records_stored_total", tenant="acme"), 1)

    def test_a_short_store_outage_is_ridden_out(self):
        server, processor, store, _ = self.make(batch_max_records=2)
        real = store.send
        failures = [StoreUnavailable("busy"), StoreUnavailable("busy")]

        def flaky(body):
            if failures:
                raise failures.pop()
            return real(body)

        store.send = flaky
        post(server, "a")
        post(server, "b")
        processor.flush()
        self.assertEqual([row["message"] for row in store.rows], ["a", "b"])

    def test_bad_settings_are_noticed(self):
        for settings in ({"batch_max_records": 0}, {"batch_max_bytes": 2_000_000}, {"batch_max_wait": 0}):
            with self.assertRaises(ValueError):
                check_settings(Config(**settings))

    def test_settings_come_from_the_environment(self):
        config = Config.from_env({"INTAKE_BATCH_MAX_RECORDS": "7", "INTAKE_BATCHING": "0"})
        self.assertEqual(config.batch_max_records, 7)
        self.assertFalse(config.batching)

    def test_close_stops_the_writer(self):
        _, processor, _, _ = self.make()
        processor.close()
        self.assertFalse(processor._writer.is_alive())


if __name__ == "__main__":
    unittest.main()
