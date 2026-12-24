import base64
from .base import ApiTest


def b64(text):
    return base64.urlsafe_b64encode(text.encode()).decode()


class Completeness(ApiTest):
    def everything(self):
        """Rows with shared times, times a fraction apart, and ids that don't follow time."""
        made = [self.make(50), self.make(40), self.make(40), self.make(40), self.make(30, micro=900), self.make(30, micro=500),
                self.make(30, micro=100), self.make(20), self.make(60), self.make(10), self.make(40), self.make(5), self.make(30, micro=500)]
        return made

    def check(self, rows, made):
        ids = [t["id"] for t in rows]
        self.assertEqual(len(ids), len(set(ids)), "a row came twice")
        self.assertEqual(set(ids), {t.id for t in made}, "a row went missing")
        when = {t.id: t.created_at for t in made}
        self.assertEqual([when[i] for i in ids], sorted(when.values(), reverse=True))

    def test_every_page_size(self):
        made = self.everything()
        for limit in (1, 2, 3, 5, 12, 13, 100):
            with self.subTest(limit=limit):
                self.check(self.walk(limit), made)

    def test_rows_written_while_paging(self):
        made = self.everything()
        late = []

        def add():
            late.extend([self.make(70), self.make(60), self.make(1), self.make(40)])

        ids = [t["id"] for t in self.walk(2, between_pages=add)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual({t.id for t in made}, set(ids))

    def test_other_accounts_stay_out(self):
        from ledger.models import Account
        other = Account.objects.create(user=self.ben, name="Ben")
        mine = [self.make(0), self.make(0)]
        self.make(0, account=other)
        self.make(0, account=other)
        self.check(self.walk(1), mine)


class BadCursors(ApiTest):
    def test_rubbish_is_refused(self):
        self.make()
        values = ["abc", "!!!!", "12345", "a" * 300, "====", "é", b64("hello"), b64("[]"), b64("{}"), b64('{"a": 1}'), b64("null"),
                  b64("2026-99-99T00:00:00+00:00"), base64.urlsafe_b64encode(b"\xff\xfe\x00").decode()]
        for value in values:
            with self.subTest(cursor=value[:30]):
                self.assertEqual(self.get({"cursor": value})[0], 400)


class LastPage(ApiTest):
    def test_no_cursor_when_nothing_is_left(self):
        for n in range(6):
            self.make(n)
        for limit, pages in ((6, 1), (3, 2), (2, 3)):
            with self.subTest(limit=limit):
                cursor = None
                for _ in range(pages):
                    body = self.get({"limit": limit, **({"cursor": cursor} if cursor else {})})[1]
                    cursor = body["next_cursor"]
                self.assertEqual((cursor, len(body["transactions"])), (None, limit))

    def test_empty_account(self):
        self.assertEqual(self.get(), (200, {"transactions": [], "next_cursor": None}))
