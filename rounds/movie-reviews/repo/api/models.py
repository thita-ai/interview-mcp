from django.db import models
from django.utils import timezone


class Account(models.Model):
    username = models.CharField(max_length=40, unique=True)
    token = models.CharField(max_length=64, unique=True)
    is_admin = models.BooleanField(default=False)
    joined_at = models.DateTimeField(default=timezone.now)

    is_authenticated = True


class Actor(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    followers = models.ManyToManyField(Account, related_name="following", blank=True)


class MovieQuerySet(models.QuerySet):
    def public(self):
        return self.filter(published=True)

    def titled(self, term):
        return self.filter(title__icontains=term) if term else self

    def featuring(self, actor_slug):
        return self.filter(actors__slug=actor_slug) if actor_slug else self


class Movie(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    year = models.IntegerField()
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    actors = models.ManyToManyField(Actor, related_name="movies", blank=True)

    objects = MovieQuerySet.as_manager()

    @property
    def is_public(self):
        """Out in the world: published, with a release time that has arrived."""
        return self.published and self.published_at is not None and self.published_at <= timezone.now()


class ReviewQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(hidden=False)

    def newest_first(self):
        return self.order_by("-created_at", "-pk")


class Review(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="reviews")
    rating = models.IntegerField()
    text = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    edited_at = models.DateTimeField(null=True, blank=True)
    hidden = models.BooleanField(default=False)

    objects = ReviewQuerySet.as_manager()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["movie", "author"], name="one_review_per_movie")]


class Flag(models.Model):
    """One person's report that a review breaks the rules."""

    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="flags")
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="flags")
    reason = models.CharField(max_length=200)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["review", "account"], name="one_flag_per_person")]


class WatchlistItem(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="watchlist")
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    added_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["account", "movie"], name="movie_once_per_watchlist")]


class Notification(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="notifications")
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    text = models.CharField(max_length=300)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
