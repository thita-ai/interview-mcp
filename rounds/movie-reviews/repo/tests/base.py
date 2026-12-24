import json

from django.core.cache import cache
from django.test import TransactionTestCase
from django.utils import timezone

from api.models import Account, Actor, Movie


class ApiTest(TransactionTestCase):
    def setUp(self):
        cache.clear()
        self.ana = Account.objects.create(username="ana", token="ana-token")
        self.ben = Account.objects.create(username="ben", token="ben-token")
        self.cy = Account.objects.create(username="cy", token="cy-token")
        self.admin = Account.objects.create(username="root", token="root-token", is_admin=True)
        self.kim = Actor.objects.create(slug="kim-vale", name="Kim Vale")
        self.oz = Actor.objects.create(slug="oz-hart", name="Oz Hart")
        self.tide = self.movie("low-tide", "Low Tide")
        self.lamp = self.movie("the-lamp", "The Lamp")
        self.draft = self.movie("night-bus", "Night Bus", published=False)

    def movie(self, slug, title, published=True):
        m = Movie.objects.create(slug=slug, title=title, year=2026, published=published,
                                 published_at=timezone.now() if published else None)
        m.actors.add(self.kim, self.oz)
        return m

    def call(self, method, path, who=None, data=None):
        headers = {"Authorization": f"Bearer {who.token}"} if who else {}
        body = "" if data is None else json.dumps(data)
        r = self.client.generic(method, "/api/" + path, body, content_type="application/json", headers=headers)
        return r.status_code, r.json()

    def review(self, who, slug="low-tide", rating=4, text="Good fun"):
        return self.call("POST", f"movies/{slug}/reviews", who, {"rating": rating, "text": text})
