from datetime import datetime, timedelta, timezone

from django.test import TestCase

from ledger.models import Account, Asset, Counterparty, Fee, Transaction, User

NOON = datetime(2026, 5, 4, 12, 0, tzinfo=timezone.utc)


class ApiTest(TestCase):
    def setUp(self):
        self.ana = User.objects.create(email="ana@example.com", token="ana-token")
        self.ben = User.objects.create(email="ben@example.com", token="ben-token")
        self.account = Account.objects.create(user=self.ana, name="Main")
        self.btc = Asset.objects.create(symbol="BTC")
        self.eth = Asset.objects.create(symbol="ETH")

    def make(self, seconds=0, *, micro=0, amount=1000, kind="buy", asset=None, who=None, account=None, fees=()):
        """One transaction, `seconds` after noon."""
        txn = Transaction.objects.create(
            account=account or self.account, asset=asset or self.btc, type=kind, amount_cents=amount,
            counterparty=Counterparty.objects.create(name=who) if who else None,
            created_at=NOON + timedelta(seconds=seconds, microseconds=micro))
        for cents in fees:
            Fee.objects.create(transaction=txn, kind="network", amount_cents=cents)
        return txn

    def get(self, params=None, token="ana-token", account=None):
        path = f"/api/accounts/{(account or self.account).id}/transactions"
        r = self.client.get(path, params or {}, headers={"Authorization": f"Bearer {token}"})
        return r.status_code, r.json()

    def walk(self, limit, params=None, cursor=None, between_pages=None):
        """Every row from every page."""
        rows = []
        for _ in range(200):
            query = {**(params or {}), "limit": limit, **({"cursor": cursor} if cursor else {})}
            status, body = self.get(query)
            self.assertEqual(status, 200, body)
            self.assertLessEqual(len(body["transactions"]), limit)
            rows += body["transactions"]
            cursor = body["next_cursor"]
            if cursor is None:
                return rows
            if between_pages:
                between_pages()
                between_pages = None
        self.fail("the pages never end")
