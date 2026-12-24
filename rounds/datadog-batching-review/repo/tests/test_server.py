import unittest

from tests.support import post, service


class Intake(unittest.TestCase):
    def setUp(self):
        self.server, self.processor, self.store, self.clock = service()
        self.addCleanup(self.processor.close)

    def test_a_record_is_accepted(self):
        self.assertEqual(post(self.server).status, 202)

    def test_batching_can_be_turned_off(self):
        server, processor, store, _ = service(batching=False)
        self.assertEqual(post(server).status, 202)
        self.assertEqual(len(store.rows), 1)

    def test_the_tenant_comes_from_the_key(self):
        self.assertEqual(post(self.server, key="nobody").status, 401)

    def test_a_bad_level_is_refused(self):
        self.assertEqual(post(self.server, level="shout").status, 400)

    def test_nothing_new_while_shutting_down(self):
        self.server.stop_accepting()
        self.assertEqual(post(self.server).status, 503)


if __name__ == "__main__":
    unittest.main()
