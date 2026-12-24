from django.db import connection
from django.test.utils import CaptureQueriesContext

from .base import ApiTest


class Load(ApiTest):
    def setUp(self):
        super().setUp()
        self.made = [self.make(n // 3, amount=(n % 9) * 100, who=f"Shop {n}" if n % 5 else None, asset=self.btc if n % 2 else self.eth,
                              fees=(10, 5)[: n % 3]) for n in range(110)]

    def test_queries_do_not_grow_with_the_page(self):
        for params in ({}, {"sort": "amount"}, {"type": "buy", "asset": "BTC"}, {"sort": "amount", "asset": "ETH"}):
            for limit in (10, 100):
                with self.subTest(params=params, limit=limit):
                    with CaptureQueriesContext(connection) as queries:
                        status, first = self.get({**params, "limit": limit})
                    self.assertEqual(status, 200)
                    self.assertLessEqual(len(queries), 8)
                    if first["next_cursor"]:
                        with CaptureQueriesContext(connection) as queries:
                            self.assertEqual(self.get({**params, "limit": limit, "cursor": first["next_cursor"]})[0], 200)
                        self.assertLessEqual(len(queries), 8)

    def test_rows_still_say_the_same(self):
        by_id = {t.id: t for t in self.made}
        for params in ({}, {"sort": "amount"}):
            rows = self.walk(40, params)
            self.assertEqual(len(rows), 110)
            for row in rows:
                t = by_id[row["id"]]
                self.assertEqual(
                    (row["asset"], row["counterparty"], row["fee_cents"], row["amount_cents"]),
                    (t.asset.symbol, t.counterparty.name if t.counterparty else None, sum(f.amount_cents for f in t.fees.all()), t.amount_cents))
