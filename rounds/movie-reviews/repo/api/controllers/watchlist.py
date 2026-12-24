from django.urls import path

from .. import serializers
from ..http import ApiError, body_of, endpoint
from ..models import WatchlistItem
from ..pagination import paginate
from ..services import catalogue


def index(request):
    items = (request.account.watchlist.filter(movie__published=True)
             .select_related("movie")
             .order_by("added_at", "pk"))
    page = paginate(request, items)
    return 200, {"movies": [serializers.movie(item.movie) for item in page.items], **page.meta()}


def add(request):
    slug = body_of(request).get("movie")
    if not isinstance(slug, str):
        raise ApiError(400, "Movie is required")
    movie = catalogue.find_public(slug)
    _, created = WatchlistItem.objects.get_or_create(account=request.account, movie=movie)
    return (201 if created else 200), serializers.movie(movie)


def remove(request, slug):
    deleted, _ = request.account.watchlist.filter(movie__slug=slug).delete()
    if not deleted:
        raise ApiError(404, "Not on your watchlist")
    return 200, {"removed": slug}


routes = [
    path("watchlist", endpoint(GET=index, POST=add), name="watchlist"),
    path("watchlist/<slug:slug>", endpoint(DELETE=remove), name="watchlist-item"),
]
