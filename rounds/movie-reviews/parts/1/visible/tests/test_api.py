from .base import ApiTest


class MovieTests(ApiTest):
    def test_lists_published_movies(self):
        status, body = self.call("GET", "movies")
        self.assertEqual((status, [m["slug"] for m in body["movies"]], body["total"]), (200, ["low-tide", "the-lamp"], 2))

    def test_top_movies(self):
        self.review(self.ana, rating=5)
        self.review(self.ben, rating=4)
        status, body = self.call("GET", "movies/top")
        self.assertEqual(status, 200)
        self.assertEqual([(m["slug"], m["average"], m["reviews"]) for m in body["movies"]], [("low-tide", 4.5, 2)])

    def test_publish_needs_an_account(self):
        status, body = self.call("POST", "movies/night-bus/publish")
        self.assertEqual((status, body), (401, {"error": "Sign in first"}))

    def test_publish_tells_followers(self):
        self.call("POST", "actors/kim-vale/follow", self.ana)
        status, body = self.call("POST", "movies/night-bus/publish", self.admin)
        self.assertEqual((status, body["notified"]), (200, 1))
        _, inbox = self.call("GET", "notifications", self.ana)
        self.assertEqual(inbox["notifications"][0]["text"], "Night Bus (2026) is out now")


class ReviewTests(ApiTest):
    def test_post_and_edit(self):
        status, review = self.review(self.ana)
        self.assertEqual(status, 201)
        status, review = self.call("PATCH", f"reviews/{review['id']}", self.ana, {"rating": 2})
        self.assertEqual((status, review["rating"], review["edited"]), (200, 2, True))

    def test_banned_word(self):
        status, body = self.review(self.ana, text="Total garbage...avoid")
        self.assertEqual((status, body), (422, {"error": "Review contains a banned word"}))

    def test_posts_and_edits_share_the_limit(self):
        _, review = self.review(self.ana)
        for rating in (1, 2, 3, 4):
            self.assertEqual(self.call("PATCH", f"reviews/{review['id']}", self.ana, {"rating": rating})[0], 200)
        self.assertEqual(self.review(self.ana, slug="the-lamp")[0], 429)


class AccountTests(ApiTest):
    def test_watchlist(self):
        self.assertEqual(self.call("POST", "watchlist", self.ana, {"movie": "low-tide"})[0], 201)
        self.assertEqual(self.call("POST", "watchlist", self.ana, {"movie": "low-tide"})[0], 200)
        self.assertEqual(self.call("DELETE", "watchlist/low-tide", self.ana)[0], 200)
        self.assertEqual(self.call("DELETE", "watchlist/low-tide", self.ana)[0], 404)

    def test_unread_badge(self):
        _, review = self.review(self.ana, text="Not for me")
        self.call("POST", f"reviews/{review['id']}/flag", self.ben, {"reason": "Spoils the ending"})
        self.assertEqual(self.call("GET", "notifications", self.ben)[1]["unread"], 0)
        self.call("POST", f"moderation/reviews/{review['id']}/hide", self.admin)
        _, inbox = self.call("GET", "notifications", self.ben)
        self.assertEqual((len(inbox["notifications"]), inbox["unread"]), (1, 1))
