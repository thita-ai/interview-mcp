"""Adding, changing and releasing movies and actors."""
from django.db import transaction
from django.utils import timezone

from ..http import ApiError
from ..models import Actor, Movie
from . import notify

# These are lists under movies/, so no movie can be called by them.
RESERVED_SLUGS = {"top", "recent"}


def find_public(slug):
    movie = Movie.objects.public().filter(slug=slug).first()
    if movie is None:
        raise ApiError(404, "Movie not found")
    return movie


def find_any(slug):
    movie = Movie.objects.filter(slug=slug).first()
    if movie is None:
        raise ApiError(404, "Movie not found")
    return movie


def find_actor(slug):
    actor = Actor.objects.filter(slug=slug).first()
    if actor is None:
        raise ApiError(404, "Actor not found")
    return actor


def actors_named(slugs):
    found = list(Actor.objects.filter(slug__in=slugs))
    if len(found) != len(slugs):
        raise ApiError(400, "Unknown actor")
    return found


@transaction.atomic
def create_movie(slug, title, year, actor_slugs):
    if slug in RESERVED_SLUGS:
        raise ApiError(400, "That slug is reserved")
    if Movie.objects.filter(slug=slug).exists():
        raise ApiError(409, "There is already a movie with that slug")
    cast = actors_named(actor_slugs)
    movie = Movie.objects.create(slug=slug, title=title, year=year)
    movie.actors.set(cast)
    return movie


@transaction.atomic
def change_movie(movie, changes, actor_slugs=None):
    if actor_slugs is not None:
        movie.actors.set(actors_named(actor_slugs))
    for field, value in changes.items():
        setattr(movie, field, value)
    movie.save()
    return movie


def create_actor(slug, name):
    if Actor.objects.filter(slug=slug).exists():
        raise ApiError(409, "There is already an actor with that slug")
    return Actor.objects.create(slug=slug, name=name)


@transaction.atomic
def publish(movie):
    """Release a draft and tell the people waiting for it. Returns how many were told."""
    claimed = Movie.objects.filter(pk=movie.pk, published=False).update(published=True, published_at=timezone.now())
    if not claimed:
        raise ApiError(409, "Already published")
    movie.refresh_from_db()
    return notify.new_release(movie)
