from django.urls import path

from .. import serializers
from ..http import body_of, endpoint
from ..models import Movie
from ..pagination import paginate
from ..services import catalogue


def index(request):
    movies = (Movie.objects.public()
              .titled(request.GET.get("q", "").strip())
              .featuring(request.GET.get("actor", ""))
              .prefetch_related("actors")
              .order_by("title", "pk"))
    page = paginate(request, movies)
    return 200, {"movies": [serializers.movie(m) for m in page.items], **page.meta()}


def show(request, slug):
    return 200, serializers.movie_detail(catalogue.find_public(slug), request.account)


def create(request):
    data = body_of(request)
    movie = catalogue.create_movie(
        slug=serializers.slug_value(data),
        title=serializers.required_text(data, "title", 200, "Title"),
        year=serializers.year_value(data),
        actor_slugs=serializers.slug_list(data, "actors"),
    )
    return 201, serializers.movie(movie)


def update(request, slug):
    movie, data = catalogue.find_any(slug), body_of(request)
    changes = {}
    if "title" in data:
        changes["title"] = serializers.required_text(data, "title", 200, "Title")
    if "year" in data:
        changes["year"] = serializers.year_value(data)
    cast = serializers.slug_list(data, "actors") if "actors" in data else None
    return 200, serializers.movie(catalogue.change_movie(movie, changes, cast))


def publish(request, slug):
    movie = catalogue.find_any(slug)
    told = catalogue.publish(movie)
    return 200, {**serializers.movie(movie), "notified": told}


routes = [
    path("movies", endpoint(GET=index, POST=create), name="movie-list"),
    path("movies/<slug:slug>", endpoint(GET=show, PATCH=update), name="movie-detail"),
    path("movies/<slug:slug>/publish", endpoint(POST=publish), name="movie-publish"),
]
