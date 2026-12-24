from django.urls import path

from .. import serializers
from ..http import body_of, endpoint
from ..models import Actor
from ..pagination import paginate
from ..services import catalogue


def index(request):
    page = paginate(request, Actor.objects.order_by("name", "pk"))
    return 200, {"actors": [serializers.actor(a, request.account) for a in page.items], **page.meta()}


def create(request):
    data = body_of(request)
    actor = catalogue.create_actor(serializers.slug_value(data), serializers.required_text(data, "name", 120, "Name"))
    return 201, serializers.actor(actor, request.account)


def show(request, slug):
    actor = catalogue.find_actor(slug)
    movies = actor.movies.public().prefetch_related("actors").order_by("-year", "title")
    return 200, {**serializers.actor(actor, request.account), "movies": [serializers.movie(m) for m in movies]}


def follow(request, slug):
    actor = catalogue.find_actor(slug)
    actor.followers.add(request.account)
    return 200, {"following": actor.slug}


def unfollow(request, slug):
    actor = catalogue.find_actor(slug)
    actor.followers.remove(request.account)
    return 200, {"unfollowed": actor.slug}


routes = [
    path("actors", endpoint(GET=index, POST=create), name="actor-list"),
    path("actors/<slug:slug>", endpoint(GET=show), name="actor-detail"),
    path("actors/<slug:slug>/follow", endpoint(POST=follow, DELETE=unfollow), name="follow"),
]
