"""Cards written to the database as it stood before the change, then migrated."""
import json

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from cards import processor

from . import fresh  # noqa: F401  (sets the hashing work factor)

BEFORE = [("customers", "0001_initial"), ("cards", "0002_card_daily_limit_cents")]


class OldCards(TransactionTestCase):
    def setUp(self):
        with connection.constraint_checks_disabled(), connection.cursor() as cursor:
            for table in connection.introspection.table_names(cursor):
                cursor.execute(f"DROP TABLE {connection.ops.quote_name(table)}")
        MigrationExecutor(connection).migrate(BEFORE)
        apps = MigrationExecutor(connection).loader.project_state(BEFORE).apps
        ana = apps.get_model("customers", "Customer").objects.create(name="Old", token="old-token")
        account = apps.get_model("customers", "Account").objects.create(customer=ana, nickname="Old", balance_cents=5000)
        Card = apps.get_model("cards", "Card")
        self.cards = {pin: Card.objects.create(account=account, token=f"old{pin}", last4="0001", pin=pin).id for pin in (4831, 123, 7, 1111)}
        # The processor holds what the old code sent it.
        processor.sent[:] = [(f"old{pin}", str(pin)) for pin in self.cards]
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def post(self, path, data, method="POST"):
        r = self.client.generic(method, "/api/" + path, json.dumps(data), content_type="application/json",
                                headers={"Authorization": "Bearer old-token"})
        return r.status_code, r.json()

    def valid(self, stored, pin):
        return self.post(f"cards/{self.cards[stored]}/pin/verify", {"pin": pin})[1].get("valid")

    def test_old_pins_still_work(self):
        self.assertTrue(self.valid(4831, "4831"))
        self.assertTrue(self.valid(123, "0123"))
        self.assertTrue(self.valid(7, "0007"))
        self.assertTrue(self.valid(1111, "1111"))

    def test_processor_holds_the_typed_string(self):
        held = dict(processor.sent)
        for stored, typed in ((4831, "4831"), (123, "0123"), (7, "0007"), (1111, "1111")):
            with self.subTest(typed=typed):
                self.assertEqual(held[f"old{stored}"], typed)

    def test_old_pins_are_not_shortened(self):
        self.assertFalse(self.valid(123, "123"))
        self.assertFalse(self.valid(7, "7"))
