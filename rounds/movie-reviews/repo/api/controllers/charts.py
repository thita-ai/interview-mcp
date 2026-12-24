"""The lists on the front page."""
from django.urls import path

from .. import serializers
from ..http import endpoint
from ..services import ratings


def top(request):
    return 200, {"movies": [serializers.chart_row(m) for m in ratings.top_movies()]}


def recent(request):
    return 200, {"movies": [serializers.movie(m) for m in ratings.recent_releases()]}


routes = [
    path("movies/top", endpoint(GET=top), name="movie-top"),
    path("movies/recent", endpoint(GET=recent), name="movie-recent"),
]
