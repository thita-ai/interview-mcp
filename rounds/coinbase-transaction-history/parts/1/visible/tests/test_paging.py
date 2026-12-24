from .base import ApiTest


class Paging(ApiTest):
    def test_newest_first_across_pages(self):
        ids = [self.make(n).id for n in range(5)]
        self.assertEqual([t["id"] for t in self.walk(2)], ids[::-1])

    def test_new_transactions_do_not_disturb_the_next_page(self):
        ids = [self.make(n).id for n in range(4)]
        rows = self.walk(2, between_pages=lambda: self.make(100))
        self.assertEqual([t["id"] for t in rows], ids[::-1])

    def test_transactions_at_the_same_time(self):
        ids = {self.make(0).id for _ in range(5)}
        self.assertEqual(sorted(t["id"] for t in self.walk(2)), sorted(ids))

    def test_damaged_cursor(self):
        self.make()
        self.assertEqual(self.get({"cursor": "bm90LWEtY3Vyc29y"})[0], 400)
