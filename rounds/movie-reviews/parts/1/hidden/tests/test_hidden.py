import json
import time

from django.test import override_settings
from django.utils import timezone

from api.models import Movie
from tests.base import ApiTest


class Helpers(ApiTest):
    def follow(self, who, actor="kim-vale"):
        return self.call("POST", f"actors/{actor}/follow", who)

    def publish(self, slug="night-bus"):
        return self.call("POST", f"movies/{slug}/publish", self.admin)

    def release(self, count):
        for n in range(count):
            self.movie(f"short-{n}", f"Short {n}", published=False)
            self.publish(f"short-{n}")

    def inbox(self, who, page=""):
        return self.call("GET", "notifications" + page, who)[1]

    def reviews(self, slug="low-tide", query=""):
        return self.call("GET", f"movies/{slug}/reviews{query}")[1]["reviews"]

    def patch(self, review, who=None, **data):
        return self.call("PATCH", f"reviews/{review['id']}", who or self.ana, data)[0]

    def flag(self, review, who=None, reason="Spoiler"):
        return self.call("POST", f"reviews/{review['id']}/flag", who or self.ben, {"reason": reason})[0]

    def moderate(self, review, action):
        return self.call("POST", f"moderation/reviews/{review['id']}/{action}", self.admin)[0]

    def raw(self, method, path, body, who):
        return self.client.generic(method, "/api/" + path, body, content_type="application/json",
                                       headers={"Authorization": f"Bearer {who.token}"}).status_code


# ---- movie pages

class TopMovies(Helpers):
    def test_open_to_everyone_and_sorted(self):
        for slug, a, b in (("low-tide", 3, 3), ("the-lamp", 5, 4)):
            self.review(self.ana, slug, a)
            self.review(self.ben, slug, b)
        status, body = self.call("GET", "movies/top")
        self.assertEqual((status, [m["slug"] for m in body["movies"]]), (200, ["the-lamp", "low-tide"]))
        self.assertEqual(body["movies"][0]["title"], "The Lamp")

    def test_one_review_is_not_enough(self):
        self.review(self.ana, "the-lamp", 5)
        status, body = self.call("GET", "movies/top")
        self.assertEqual((status, body["movies"]), (200, []))

    def test_hidden_reviews_do_not_count(self):
        _, first = self.review(self.ana, rating=1)
        self.review(self.ben, rating=5)
        self.review(self.cy, rating=4)
        self.moderate(first, "hide")
        _, body = self.call("GET", "movies/top")
        self.assertEqual([(m["average"], m["reviews"]) for m in body["movies"]], [(4.5, 2)])

    def test_recent_releases(self):
        self.publish()
        status, body = self.call("GET", "movies/recent")
        self.assertEqual((status, [m["slug"] for m in body["movies"]]), (200, ["night-bus", "the-lamp", "low-tide"]))

    def test_recent_stops_at_ten(self):
        self.release(10)
        _, body = self.call("GET", "movies/recent")
        self.assertEqual([m["slug"] for m in body["movies"]], [f"short-{n}" for n in range(9, -1, -1)])

    def test_movie_pages_still_work(self):
        status, body = self.call("GET", "movies/low-tide")
        self.assertEqual((status, body["title"], body["average"], body["reviews"], body["on_watchlist"]),
                         (200, "Low Tide", None, 0, False))
        self.assertEqual(self.call("GET", "movies/night-bus")[0], 404)


# ---- access

class Access(Helpers):
    ADMIN_ONLY = (("POST", "movies", {"slug": "x", "title": "X", "year": 2026}),
                  ("PATCH", "movies/low-tide", {"title": "Changed"}),
                  ("POST", "movies/night-bus/publish", None),
                  ("POST", "actors", {"slug": "a-b", "name": "A B"}),
                  ("GET", "moderation/flags", None),
                  ("POST", "moderation/reviews/1/hide", None),
                  ("POST", "moderation/reviews/1/restore", None),
                  ("POST", "moderation/reviews/1/dismiss", None))
    SIGNED_IN = (("POST", "movies/low-tide/reviews"), ("PATCH", "reviews/1"), ("DELETE", "reviews/1"),
                 ("POST", "reviews/1/flag"), ("POST", "actors/kim-vale/follow"), ("DELETE", "actors/kim-vale/follow"),
                 ("GET", "watchlist"), ("POST", "watchlist"), ("DELETE", "watchlist/low-tide"),
                 ("GET", "notifications"), ("POST", "notifications/read"), ("POST", "notifications/1/read"),
                 ("GET", "me"), ("GET", "me/reviews"))

    def test_admin_endpoints_without_an_account(self):
        for method, path, data in self.ADMIN_ONLY:
            self.assertEqual(self.call(method, path, None, data), (401, {"error": "Sign in first"}), path)

    def test_admin_endpoints_with_a_bad_token(self):
        for method, path, data in self.ADMIN_ONLY:
            r = self.client.generic(method, "/api/" + path, headers={"Authorization": "Bearer nope"})
            self.assertEqual(r.status_code, 401, path)

    def test_member_is_403(self):
        for method, path, data in self.ADMIN_ONLY:
            self.assertEqual(self.call(method, path, self.ana, data), (403, {"error": "Admins only"}), path)
        self.assertEqual(Movie.objects.get(slug="low-tide").title, "Low Tide")

    def test_signed_in_endpoints_without_an_account(self):
        for method, path in self.SIGNED_IN:
            self.assertEqual(self.call(method, path), (401, {"error": "Sign in first"}), path)

    def test_reading_needs_no_account(self):
        for path in ("movies", "movies/low-tide", "movies/low-tide/reviews", "actors", "actors/kim-vale"):
            self.assertEqual(self.call("GET", path)[0], 200, path)


# ---- publishing

class Publishing(Helpers):
    def test_told_once_when_following_two_actors(self):
        self.follow(self.ana)
        self.follow(self.ana, "oz-hart")
        status, body = self.publish()
        self.assertEqual((status, body["notified"], body["slug"]), (200, 1, "night-bus"))
        self.assertEqual(len(self.inbox(self.ana)["notifications"]), 1)

    def test_every_follower_is_told(self):
        self.follow(self.ana)
        self.follow(self.ben, "oz-hart")
        self.assertEqual(self.publish()[1]["notified"], 2)
        for who in (self.ana, self.ben):
            self.assertEqual([n["text"] for n in self.inbox(who)["notifications"]], ["Night Bus (2026) is out now"])
        self.assertEqual(self.inbox(self.cy)["notifications"], [])

    def test_publishing_twice_tells_nobody_again(self):
        self.follow(self.ana)
        self.publish()
        self.assertEqual(self.publish()[0], 409)
        self.assertEqual(len(self.inbox(self.ana)["notifications"]), 1)

    def test_a_movie_added_by_an_admin(self):
        self.follow(self.ana)
        made = self.call("POST", "movies", self.admin,
                         {"slug": "salt-road", "title": "Salt Road", "year": 2025, "actors": ["kim-vale"]})
        self.assertEqual(made[0], 201)
        self.assertEqual(self.call("GET", "movies/salt-road")[0], 404)
        self.assertEqual(self.publish("salt-road")[1]["notified"], 1)
        self.assertEqual(self.call("GET", "movies/salt-road")[0], 200)


# ---- banned words

class Moderation(Helpers):
    def test_punctuation_and_case(self):
        for text in ("GARBAGE", "Pure (garbage).", "garbage, honestly", "\"Garbage\"", "garbage,honestly",
                     "garbage/nonsense", "so_garbage_", "An idiot's plot", "a bad-ass hero", "total—garbage",
                     "fine\ngarbage\nfine", "“idiot”", "what an ass?!", "trash:idiot;done"):
            self.assertEqual(self.review(self.ana, text=text)[0], 422, text)

    def test_longer_words_are_fine(self):
        text = "A classic. The garbageman and two idiots pass the assassin an ass2 badge, a masterclass"
        self.assertEqual(self.review(self.ana, text=text)[0], 201)

    def test_edits_are_checked(self):
        _, review = self.review(self.ana)
        for text in ("What an idiot!", "pure...garbage"):
            self.assertEqual(self.patch(review, text=text), 422, text)
        self.assertEqual(self.reviews()[0]["text"], "Good fun")

    def test_the_list_comes_from_settings(self):
        with override_settings(BANNED_WORDS=["Turnip"]):
            self.assertEqual(self.review(self.ana, text="what a turnip,really")[0], 422)
            self.assertEqual(self.review(self.ana, text="garbage")[0], 201)


# ---- rate limit

class RateLimit(Helpers):
    def spend_all(self):
        _, review = self.review(self.ana)
        for _ in range(4):
            self.assertEqual(self.patch(review, rating=3), 200)
        return review

    def test_posts_and_edits_in_any_order(self):
        _, one = self.review(self.ana)
        self.assertEqual(self.patch(one, rating=2), 200)
        _, two = self.review(self.ana, "the-lamp")
        self.assertEqual(self.patch(two, rating=2), 200)
        self.assertEqual(self.patch(one, rating=1), 200)
        self.assertEqual(self.patch(two, rating=1), 429)

    def test_the_message(self):
        review = self.spend_all()
        self.assertEqual(self.call("PATCH", f"reviews/{review['id']}", self.ana, {"rating": 1}),
                         (429, {"error": "Too many reviews, try again in a minute"}))
        self.assertEqual(self.reviews()[0]["rating"], 3)

    def test_each_account_has_its_own(self):
        self.spend_all()
        self.assertEqual(self.review(self.ben)[0], 201)

    def test_deleting_uses_none(self):
        _, review = self.review(self.ana)
        self.assertEqual(self.call("DELETE", f"reviews/{review['id']}", self.ana)[0], 200)
        for _ in range(4):
            _, review = self.review(self.ana)
            self.call("DELETE", f"reviews/{review['id']}", self.ana)
        self.assertEqual(self.review(self.ana)[0], 429)

    def test_opens_again_when_the_window_passes(self):
        with override_settings(REVIEW_WINDOW_SECONDS=2):
            _, review = self.review(self.ana)
            for _ in range(5):
                self.patch(review, rating=3)
            time.sleep(3.2)
            self.assertEqual(self.patch(review, rating=2), 200)

    def test_refused_attempts_after_the_limit_are_free(self):
        with override_settings(REVIEW_WINDOW_SECONDS=4):
            _, review = self.review(self.ana)
            for _ in range(4):
                self.patch(review, rating=3)
            time.sleep(1.5)
            for _ in range(5):
                self.patch(review, rating=3)
            time.sleep(3)
            self.assertEqual(self.patch(review, rating=2), 200)

    def test_the_limit_comes_from_settings(self):
        with override_settings(REVIEW_LIMIT=2):
            _, review = self.review(self.ana)
            self.assertEqual([self.patch(review, rating=3), self.patch(review, rating=3)], [200, 429])

    def assert_free(self, refused, status, times=6):
        """Refusals before and between real actions leave all five."""
        _, review = self.review(self.ana)
        for _ in range(times):
            self.assertEqual(refused(review), status)
        self.assertEqual([self.patch(review, rating=3) for _ in range(4)], [200] * 4)

    def test_bad_values_are_free(self):
        self.assert_free(lambda r: self.patch(r, rating=9), 400)

    def test_empty_edits_are_free(self):
        self.assert_free(lambda r: self.patch(r), 400)

    def test_broken_bodies_are_free(self):
        self.assert_free(lambda r: self.raw("PATCH", f"reviews/{r['id']}", "{", self.ana), 400)

    def test_banned_words_are_free(self):
        self.assert_free(lambda r: self.patch(r, text="garbage"), 422)
        self.assertEqual(self.review(self.ben, text="idiot")[0], 422)

    def test_duplicates_are_free(self):
        self.assert_free(lambda r: self.review(self.ana)[0], 409)

    def test_other_peoples_reviews_are_free(self):
        _, other = self.review(self.ben)
        self.assert_free(lambda r: self.patch(other, rating=1), 403)

    def test_missing_things_are_free(self):
        self.assert_free(lambda r: self.review(self.ana, "nowhere")[0], 404)
        self.assertEqual(self.patch({"id": 9999}, rating=1), 404)

    def test_flags_do_not_use_review_actions(self):
        review = self.review(self.ben)[1]
        for who in (self.ana, self.cy):
            self.assertEqual(self.flag(review, who), 201)
        self.assertEqual([self.review(self.ana, slug)[0] for slug in ("low-tide", "the-lamp")], [201, 201])
        _, mine = self.call("GET", "me/reviews", self.ana)
        self.assertEqual([self.patch(mine["reviews"][0], rating=2) for _ in range(3)], [200] * 3)

    def test_review_actions_do_not_use_flags(self):
        other = self.review(self.ben)[1]
        self.review(self.ana, "the-lamp")
        _, mine = self.call("GET", "me/reviews", self.ana)
        for _ in range(4):
            self.patch(mine["reviews"][0], rating=3)
        self.assertEqual(self.flag(other, self.ana), 201)


# ---- notification badge

class Badge(Helpers):
    def flagged(self):
        _, review = self.review(self.ana)
        self.flag(review, self.ben)
        self.flag(review, self.cy)
        return review

    def test_goes_up_for_everyone_who_flagged(self):
        review = self.flagged()
        for who in (self.ana, self.ben, self.cy):
            self.assertEqual(self.inbox(who)["unread"], 0)
        self.moderate(review, "hide")
        for who in (self.ana, self.ben, self.cy):
            self.assertEqual(self.inbox(who)["unread"], 1)

    def test_goes_up_after_a_release(self):
        self.follow(self.ana)
        self.follow(self.ben)
        self.assertEqual([self.inbox(self.ana)["unread"], self.inbox(self.ben)["unread"]], [0, 0])
        self.publish()
        self.assertEqual([self.inbox(self.ana)["unread"], self.inbox(self.ben)["unread"]], [1, 1])
        self.release(2)
        self.assertEqual(self.inbox(self.ben)["unread"], 3)

    def test_me_shows_the_same_number(self):
        self.follow(self.ben)
        self.assertEqual(self.call("GET", "me", self.ben)[1]["unread"], 0)
        self.publish()
        self.assertEqual(self.call("GET", "me", self.ben)[1]["unread"], 1)
        _, review = self.review(self.ana)
        self.flag(review)
        self.moderate(review, "hide")
        self.assertEqual(self.call("GET", "me", self.ben)[1]["unread"], 2)

    def test_counts_more_than_a_page(self):
        self.follow(self.ana)
        self.release(52)
        first = self.inbox(self.ana)
        self.assertEqual((first["unread"], first["total"], len(first["notifications"])), (52, 52, 10))
        last = self.inbox(self.ana, "?page=6")
        self.assertEqual((last["unread"], len(last["notifications"])), (52, 2))

    def test_goes_down_as_they_are_read(self):
        self.follow(self.ana)
        self.follow(self.ben)
        self.release(3)
        newest = self.inbox(self.ana)["notifications"][0]
        self.assertEqual(self.call("POST", f"notifications/{newest['id']}/read", self.ana)[0], 200)
        self.assertEqual(self.inbox(self.ana)["unread"], 2)
        self.assertEqual(self.call("POST", "notifications/read", self.ana)[0], 200)
        after = self.inbox(self.ana)
        self.assertEqual((after["unread"], [n["read"] for n in after["notifications"]]), (0, [True] * 3))
        self.assertEqual(self.inbox(self.ben)["unread"], 3)
        self.release_one()
        self.assertEqual(self.inbox(self.ana)["unread"], 1)

    def release_one(self):
        self.movie("last-one", "Last One", published=False)
        self.publish("last-one")


# ---- everything else the README promises

class Movies(Helpers):
    def test_search_and_actor(self):
        self.tide.actors.remove(self.oz)
        for query, want in (("?q=LAMP", ["the-lamp"]), ("?actor=oz-hart", ["the-lamp"]), ("?q=night", []),
                            ("?q=o&actor=kim-vale", ["low-tide"])):
            self.assertEqual([m["slug"] for m in self.call("GET", "movies" + query)[1]["movies"]], want, query)

    def test_pages(self):
        for n in range(11):
            self.movie(f"m-{n}", f"Z {n:02}")
        _, two = self.call("GET", "movies?page=2")
        self.assertEqual((two["page"], two["total"], len(two["movies"])), (2, 13, 3))
        self.assertEqual(self.call("GET", "movies?page=9")[1]["movies"], [])
        for bad in ("0", "-1", "x", "1.5"):
            self.assertEqual(self.call("GET", "movies?page=" + bad)[0], 400, bad)

    def test_admin_changes(self):
        status, body = self.call("PATCH", "movies/night-bus", self.admin, {"title": "Night Coach", "actors": ["oz-hart"]})
        self.assertEqual((status, body["title"], body["actors"]), (200, "Night Coach", ["oz-hart"]))
        self.assertEqual(self.call("PATCH", "movies/low-tide", self.admin, {"year": "soon"})[0], 400)
        self.assertEqual(self.call("PATCH", "movies/low-tide", self.admin, {"title": "New", "actors": ["nobody"]})[0], 400)
        self.assertEqual(self.call("GET", "movies/low-tide")[1]["title"], "Low Tide")

    def test_admin_adds(self):
        new = {"slug": "salt-road", "title": "Salt Road", "year": 2025, "actors": ["kim-vale"]}
        self.assertEqual(self.call("POST", "movies", self.admin, new), (201, new))
        self.assertEqual(self.call("POST", "movies", self.admin, new)[0], 409)
        for slug in ("top", "recent"):
            self.assertEqual(self.call("POST", "movies", self.admin, {**new, "slug": slug})[0], 400)

    def test_missing_movies(self):
        self.assertEqual(self.call("GET", "movies/nowhere")[0], 404)
        self.assertEqual(self.call("POST", "movies/nowhere/publish", self.admin)[0], 404)
        self.assertEqual(self.call("GET", "movies/night-bus/reviews")[0], 404)
        self.assertEqual(self.review(self.ana, "night-bus")[0], 404)

    def test_methods(self):
        self.assertEqual(self.call("DELETE", "movies/low-tide", self.admin)[0], 405)
        self.assertEqual(self.call("POST", "movies/top", self.admin)[0], 405)


class Reviews(Helpers):
    def test_shape(self):
        status, body = self.review(self.ana)
        self.assertEqual((status, {k: body[k] for k in ("movie", "author", "rating", "text", "edited")}),
                         (201, {"movie": "low-tide", "author": "ana", "rating": 4, "text": "Good fun", "edited": False}))

    def test_one_per_movie(self):
        self.review(self.ana)
        self.assertEqual(self.review(self.ana)[0], 409)
        self.assertEqual(len(self.reviews()), 1)

    def test_only_the_author_changes_or_deletes(self):
        _, review = self.review(self.ana)
        for who in (self.ben, self.admin):
            self.assertEqual(self.patch(review, who, rating=1), 403)
            self.assertEqual(self.call("DELETE", f"reviews/{review['id']}", who)[0], 403)
        self.assertEqual([r["rating"] for r in self.reviews()], [4])

    def test_delete_removes(self):
        _, review = self.review(self.ana)
        self.assertEqual(self.call("DELETE", f"reviews/{review['id']}", self.ana)[0], 200)
        self.assertEqual(self.reviews(), [])
        self.assertEqual(self.call("DELETE", f"reviews/{review['id']}", self.ana)[0], 404)

    def test_order(self):
        self.review(self.ana, rating=3)
        self.review(self.ben, rating=5)
        self.review(self.cy, rating=1)
        for query, want in (("", ["cy", "ben", "ana"]), ("?sort=highest", ["ben", "ana", "cy"]),
                            ("?sort=lowest", ["cy", "ana", "ben"])):
            self.assertEqual([r["author"] for r in self.reviews(query=query)], want, query)

    def test_values(self):
        for data in ({"rating": 0, "text": "x"}, {"rating": 6, "text": "x"}, {"rating": 3.5, "text": "x"},
                     {"rating": "3", "text": "x"}, {"rating": True, "text": "x"}, {"rating": 3, "text": "   "},
                     {"rating": 3}, {"text": "x"}, {"rating": 3, "text": 5}, {"rating": 3, "text": "x" * 2001}):
            self.assertEqual(self.call("POST", "movies/low-tide/reviews", self.ana, data)[0], 400, str(data)[:50])
        for body in ("[1]", "{", json.dumps({"rating": 3, "text": "\ud800"}), "[" * 100000):
            self.assertEqual(self.raw("POST", "movies/low-tide/reviews", body, self.ana), 400, body[:20])
        self.assertEqual(self.review(self.ana, text="x" * 2000)[0], 201)


class Flags(Helpers):
    def test_rules(self):
        _, review = self.review(self.ana)
        self.assertEqual(self.flag(review, self.ana), 403)
        self.assertEqual(self.flag(review, self.ben, "  "), 400)
        self.assertEqual(self.flag(review), 201)
        self.assertEqual(self.flag(review), 409)
        self.assertEqual(self.flag({"id": 9999}), 404)

    def test_queue(self):
        _, a = self.review(self.ana)
        _, b = self.review(self.ben)
        self.flag(a, self.cy, "Rude")
        self.flag(b, self.ana)
        self.flag(b, self.cy)
        _, body = self.call("GET", "moderation/flags", self.admin)
        self.assertEqual([(r["id"], r["flags"]) for r in body["reviews"]], [(b["id"], 2), (a["id"], 1)])
        self.assertEqual((body["total"], body["reviews"][1]["reasons"]), (2, ["Rude"]))

    def test_hide_and_restore(self):
        _, review = self.review(self.ana)
        self.flag(review)
        self.assertEqual(self.moderate(review, "restore"), 409)
        self.assertEqual(self.moderate(review, "hide"), 200)
        self.assertEqual(self.moderate(review, "hide"), 409)
        self.assertEqual(self.reviews(), [])
        self.assertEqual(self.call("GET", "moderation/flags", self.admin)[1]["reviews"], [])
        self.assertEqual(self.flag(review, self.cy), 404)
        self.assertEqual(self.call("GET", "me/reviews", self.ana)[1]["reviews"][0]["hidden"], True)
        self.assertEqual(self.call("GET", "movies/low-tide")[1]["reviews"], 0)
        self.assertEqual(self.inbox(self.ana)["notifications"][0]["text"], "Your review of Low Tide was hidden")
        self.assertEqual(self.inbox(self.ben)["notifications"][0]["text"], "A review you flagged on Low Tide was removed")
        self.assertEqual(self.moderate(review, "restore"), 200)
        self.assertEqual(len(self.reviews()), 1)
        self.assertEqual(self.call("GET", "moderation/flags", self.admin)[1]["reviews"], [])

    def test_dismiss(self):
        _, review = self.review(self.ana)
        self.assertEqual(self.moderate(review, "dismiss"), 409)
        self.flag(review)
        self.assertEqual(self.moderate(review, "dismiss"), 200)
        self.assertEqual(self.call("GET", "moderation/flags", self.admin)[1]["reviews"], [])
        self.assertEqual(len(self.reviews()), 1)

    def test_ten_a_minute(self):
        ids = []
        for n in range(11):
            self.movie(f"f-{n}", f"F {n}")
            ids.append(self.review((self.ana, self.cy, self.admin)[n % 3], f"f-{n}")[1])
        self.assertEqual(self.flag(ids[0], reason=" "), 400)
        self.assertEqual([self.flag(r) for r in ids[:10]], [201] * 10)
        self.assertEqual(self.flag(ids[10]), 429)


    def test_refused_flags_are_free(self):
        _, other = self.review(self.ben)
        _, mine = self.review(self.ana)
        _, third = self.review(self.cy)
        with override_settings(FLAG_LIMIT=2):
            self.assertEqual(self.flag(other, self.ana), 201)
            for _ in range(3):
                self.assertEqual(self.flag(other, self.ana), 409)
                self.assertEqual(self.flag(mine, self.ana), 403)
                self.assertEqual(self.flag({"id": 9999}, self.ana), 404)
                self.assertEqual(self.flag(third, self.ana, "x" * 201), 400)
            self.assertEqual(self.flag(third, self.ana, "x" * 200), 201)

    def test_flags_open_again(self):
        ids = [self.review(who)[1] for who in (self.ben, self.cy)]
        with override_settings(FLAG_LIMIT=1, FLAG_WINDOW_SECONDS=2):
            self.assertEqual(self.flag(ids[0], self.ana), 201)
            time.sleep(3.2)
            self.assertEqual(self.flag(ids[1], self.ana), 201)


class Lists(Helpers):
    def test_every_list_has_pages(self):
        _, review = self.review(self.ana)
        self.flag(review)
        self.call("POST", "watchlist", self.ana, {"movie": "low-tide"})
        for path, key, who, total in (("movies/low-tide/reviews", "reviews", None, 1), ("actors", "actors", None, 2),
                                      ("watchlist", "movies", self.ana, 1), ("me/reviews", "reviews", self.ana, 1),
                                      ("moderation/flags", "reviews", self.admin, 1)):
            _, body = self.call("GET", path, who)
            self.assertEqual((body["page"], body["total"], len(body[key])), (1, total, total), path)
            _, body = self.call("GET", path + "?page=2", who)
            self.assertEqual((body["page"], body["total"], body[key]), (2, total, []), path)
            self.assertEqual(self.call("GET", path + "?page=0", who)[0], 400, path)

    def test_ten_to_a_page(self):
        for n in range(11):
            self.movie(f"p-{n}", f"P {n:02}")
            self.call("POST", "watchlist", self.ana, {"movie": f"p-{n}"})
        _, body = self.call("GET", "watchlist?page=2", self.ana)
        self.assertEqual(([m["slug"] for m in body["movies"]], body["total"]), (["p-10"], 11))

    def test_top_stops_at_ten(self):
        for n in range(11):
            self.movie(f"c-{n}", f"C {n:02}")
            self.review(self.ben if n < 5 else self.cy, f"c-{n}", 5)
            self.review(self.admin if n < 5 else self.ana, f"c-{n}", 4)
        _, body = self.call("GET", "movies/top")
        self.assertEqual([m["slug"] for m in body["movies"]], [f"c-{n}" for n in range(10)])


class Details(Helpers):
    def test_average(self):
        self.review(self.ana, rating=5)
        self.review(self.ben, rating=4)
        self.review(self.cy, rating=4)
        _, body = self.call("GET", "movies/low-tide")
        self.assertEqual((body["average"], body["reviews"]), (4.33, 3))

    def test_edit_both(self):
        _, review = self.review(self.ana)
        status, body = self.call("PATCH", f"reviews/{review['id']}", self.ana, {"rating": 1, "text": "Changed my mind"})
        self.assertEqual((status, body["rating"], body["text"]), (200, 1, "Changed my mind"))

    def test_actor_movies_newest_year_first(self):
        Movie.objects.filter(slug="the-lamp").update(year=2027)
        _, body = self.call("GET", "actors/kim-vale")
        self.assertEqual([m["slug"] for m in body["movies"]], ["the-lamp", "low-tide"])
        self.assertEqual(self.call("DELETE", "actors/kim-vale/follow", self.ana)[0], 200)

    def test_my_reviews(self):
        self.review(self.ana)
        _, second = self.review(self.ana, "the-lamp")
        self.moderate(second, "hide")
        _, body = self.call("GET", "me/reviews", self.ana)
        self.assertEqual([(r["movie"], r["hidden"]) for r in body["reviews"]], [("the-lamp", True), ("low-tide", False)])
        self.assertEqual(self.call("GET", "me", self.ana)[1]["reviews"], 2)

    def test_limits_on_values(self):
        movie = {"slug": "new-one", "title": "New", "year": 2000}
        for change in ({"slug": "New"}, {"slug": "a--b"}, {"slug": "a" * 51}, {"title": "x" * 201}, {"title": " "},
                       {"year": 1887}, {"year": 2101}, {"year": "2000"}):
            self.assertEqual(self.call("POST", "movies", self.admin, {**movie, **change})[0], 400, str(change)[:40])
        self.assertEqual(self.call("POST", "actors", self.admin, {"slug": "z", "name": "x" * 121})[0], 400)


class Watchlist(Helpers):
    def test_in_the_order_added(self):
        for slug in ("the-lamp", "low-tide"):
            self.assertEqual(self.call("POST", "watchlist", self.ana, {"movie": slug})[0], 201)
        _, body = self.call("GET", "watchlist", self.ana)
        self.assertEqual(([m["slug"] for m in body["movies"]], body["total"]), (["the-lamp", "low-tide"], 2))
        self.assertEqual(self.call("GET", "watchlist", self.ben)[1]["movies"], [])
        self.assertTrue(self.call("GET", "movies/low-tide", self.ana)[1]["on_watchlist"])

    def test_refusals(self):
        self.assertEqual(self.call("POST", "watchlist", self.ana, {"movie": "night-bus"})[0], 404)
        self.assertEqual(self.call("POST", "watchlist", self.ana, {})[0], 400)


class Inbox(Helpers):
    def test_newest_first(self):
        self.follow(self.ana)
        self.release(3)
        self.assertEqual([n["text"] for n in self.inbox(self.ana)["notifications"]],
                         [f"Short {n} (2026) is out now" for n in (2, 1, 0)])

    def test_only_your_own(self):
        self.follow(self.ana)
        self.publish()
        note = self.inbox(self.ana)["notifications"][0]
        self.assertEqual(self.call("POST", f"notifications/{note['id']}/read", self.ben)[0], 404)
        self.assertEqual(self.inbox(self.ana)["unread"], 1)

    def test_me(self):
        self.follow(self.ana, "oz-hart")
        self.follow(self.ana)
        self.review(self.ana)
        self.call("POST", "watchlist", self.ana, {"movie": "the-lamp"})
        self.assertEqual(self.call("GET", "me", self.ana),
                         (200, {"username": "ana", "unread": 0, "watchlist": 1, "reviews": 1,
                                "following": ["kim-vale", "oz-hart"]}))


class Actors(Helpers):
    def test_follow_and_unfollow(self):
        self.follow(self.ana)
        self.follow(self.ana)
        _, body = self.call("GET", "actors/kim-vale", self.ana)
        self.assertEqual((body["followers"], body["following"], [m["slug"] for m in body["movies"]]),
                         (1, True, ["low-tide", "the-lamp"]))
        self.assertEqual(self.call("DELETE", "actors/kim-vale/follow", self.ana)[0], 200)
        self.assertEqual(self.call("GET", "actors/kim-vale", self.ana)[1]["followers"], 0)
        self.assertEqual(self.publish()[1]["notified"], 0)

    def test_list_and_add(self):
        status, _ = self.call("POST", "actors", self.admin, {"slug": "ada-finch", "name": "Ada Finch"})
        self.assertEqual(status, 201)
        _, body = self.call("GET", "actors")
        self.assertEqual([a["slug"] for a in body["actors"]], ["ada-finch", "kim-vale", "oz-hart"])
        self.assertEqual(self.call("POST", "actors", self.admin, {"slug": "ada-finch", "name": "Ada"})[0], 409)
        self.assertEqual(self.call("GET", "actors/nobody")[0], 404)
