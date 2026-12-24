"""Averages and charts. Hidden reviews never count."""
from django.conf import settings
from django.db.models import Avg, Count, Q

from ..models import Movie

COUNTED = Q(reviews__hidden=False)


def rounded(average):
    return None if average is None else round(average, 2)


def summary(movie):
    figures = movie.reviews.visible().aggregate(average=Avg("rating"), count=Count("pk"))
    return {"average": rounded(figures["average"]), "reviews": figures["count"]}


def top_movies():
    movies = (Movie.objects.public()
              .annotate(average=Avg("reviews__rating", filter=COUNTED), count=Count("reviews", filter=COUNTED))
              .filter(count__gte=2)
              .order_by("-average", "title"))
    return movies[: settings.CHART_SIZE]


def recent_releases():
    movies = Movie.objects.public().prefetch_related("actors").order_by("-published_at", "-pk")
    return movies[: settings.CHART_SIZE]
