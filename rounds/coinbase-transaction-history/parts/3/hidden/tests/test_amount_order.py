from datetime import timedelta

from django.db import connection

from ledger.models import Account, Transaction

from .base import NOON, ApiTest


class AmountOrder(ApiTest):
    """Counts the steps SQLite takes, not time, so the result is the same on any machine."""

    def grow(self, account, count, start):
        Transaction.objects.bulk_create(
            Transaction(account=account, asset=self.btc, type="buy", amount_cents=start + n, created_at=NOON - timedelta(seconds=start + n))
            for n in range(count))

    def first_page(self):
        steps = [0]

        def tick():
            steps[0] += 1

        connection.ensure_connection()
        connection.connection.set_progress_handler(tick, 10)
        try:
            status, body = self.get({"sort": "amount", "limit": 10})
        finally:
            connection.connection.set_progress_handler(None, 10)
        self.assertEqual(status, 200)
        return steps[0], [t["amount_cents"] for t in body["transactions"]]

    def test_the_work_does_not_grow_with_the_account(self):
        self.grow(self.account, 50, 0)
        small, amounts = self.first_page()
        self.assertEqual(amounts, list(range(49, 39, -1)))
        self.grow(self.account, 4000, 100)
        self.grow(Account.objects.create(user=self.ben, name="Ben"), 4000, 10_000)
        large, amounts = self.first_page()
        self.assertEqual(amounts, list(range(4099, 4089, -1)))
        self.assertLess(large, small * 3, f"{small} steps on the small account, {large} on the large one")
