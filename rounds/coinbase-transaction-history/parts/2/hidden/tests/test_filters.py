from .base import ApiTest


class Views(ApiTest):
    def everything(self):
        made = []
        for n, (sec, amount, kind, asset) in enumerate([
                (10, 500, "buy", "btc"), (10, 500, "buy", "btc"), (10, -700, "sell", "btc"), (20, 500, "buy", "eth"),
                (30, 0, "send", "eth"), (5, 900, "receive", "btc"), (40, 500, "buy", "btc"), (40, -700, "send", "btc"),
                (15, 900, "buy", "eth"), (15, 500, "buy", "btc"), (50, -1, "sell", "eth"), (25, 500, "receive", "btc"),
                (10, 500, "buy", "btc"), (60, 100, "buy", "btc")]):
            made.append(self.make(sec, amount=amount, kind=kind, asset=getattr(self, asset)))
        return made

    def check(self, params, made, limit=2):
        want = [t for t in made if params.get("type", t.type) == t.type and params.get("asset", t.asset.symbol) == t.asset.symbol]
        key = (lambda t: t.amount_cents) if params.get("sort") == "amount" else (lambda t: t.created_at)
        rows = self.walk(limit, params)
        ids = [t["id"] for t in rows]
        self.assertEqual(sorted(ids), sorted(t.id for t in want))
        by_id = {t.id: t for t in want}
        self.assertEqual([key(by_id[i]) for i in ids], sorted(map(key, want), reverse=True))

    def test_filters(self):
        made = self.everything()
        for params in ({"type": "buy"}, {"asset": "ETH"}, {"type": "buy", "asset": "BTC"}, {"type": "sell", "asset": "ETH"}):
            for limit in (1, 2, 5):
                with self.subTest(params=params, limit=limit):
                    self.check(params, made, limit)

    def test_by_amount(self):
        made = self.everything()
        for params in ({"sort": "amount"}, {"sort": "amount", "type": "buy"}, {"sort": "amount", "asset": "BTC", "type": "buy"}):
            for limit in (1, 2, 3, 14):
                with self.subTest(params=params, limit=limit):
                    self.check(params, made, limit)

    def test_by_amount_while_rows_are_written(self):
        made = self.everything()
        ids = [t["id"] for t in self.walk(3, {"sort": "amount"}, between_pages=lambda: [self.make(99, amount=a) for a in (5000, 900, 500, -9000)])]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual({t.id for t in made}, set(ids))

    def test_unknown_values(self):
        for params in ({"type": "gift"}, {"sort": "oldest"}):
            with self.subTest(params=params):
                self.assertEqual(self.get(params)[0], 400)


class Belonging(ApiTest):
    def setUp(self):
        super().setUp()
        for n in range(8):
            self.make(n, amount=n * 100, asset=self.btc if n % 4 else self.eth, kind="buy" if n % 3 else "sell")

    def cursor(self, params):
        status, body = self.get({**params, "limit": 2})
        self.assertEqual(status, 200)
        self.assertIsNotNone(body["next_cursor"])
        return body["next_cursor"]

    def test_wrong_view_is_refused(self):
        views = [{}, {"sort": "amount"}, {"type": "buy"}, {"type": "sell"}, {"asset": "BTC"}, {"sort": "amount", "type": "buy"}]
        for made_with in views:
            cursor = self.cursor(made_with)
            for used_with in views:
                if used_with != made_with:
                    with self.subTest(made_with=made_with, used_with=used_with):
                        self.assertEqual(self.get({**used_with, "cursor": cursor})[0], 400)

    def test_same_view_is_accepted(self):
        for params in ({"sort": "amount", "asset": "BTC"}, {"type": "buy"}):
            self.assertEqual(self.get({**params, "cursor": self.cursor(params), "limit": 50})[0], 200)
        self.assertEqual(self.get({"sort": "newest", "cursor": self.cursor({})})[0], 200)
