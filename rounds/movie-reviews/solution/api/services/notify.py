"""Writes the notifications that other parts of the service ask for."""
from ..models import Account, Notification
from . import inbox


def followers_of(movie):
    """Everyone to tell about a new release, once each. Nobody hears about a movie that isn't out."""
    if not movie.is_public:
        return Account.objects.none()
    return Account.objects.filter(following__movies=movie).distinct().order_by("pk")


def send(accounts, movie, text):
    """Give each account the same message. Returns how many were sent."""
    created = Notification.objects.bulk_create(
        [Notification(account=account, movie=movie, text=text) for account in accounts])
    for notification in created:
        inbox.forget(notification.account_id)      # bulk_create sends no signals
    return len(created)


def new_release(movie):
    return send(followers_of(movie), movie, f"{movie.title} ({movie.year}) is out now")


def review_hidden(review):
    Notification.objects.create(account=review.author, movie=review.movie,
                                text=f"Your review of {review.movie.title} was hidden")


def flags_upheld(review, reporters):
    return send(reporters, review.movie, f"A review you flagged on {review.movie.title} was removed")
