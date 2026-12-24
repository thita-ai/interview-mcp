"""Reports from readers, and what a moderator does about them."""
from django.db import transaction
from django.db.models import Count, Min

from ..http import ApiError
from ..models import Account, Flag, Review
from . import notify


def find_review(review_id):
    review = Review.objects.select_related("author", "movie").filter(pk=review_id).first()
    if review is None:
        raise ApiError(404, "Review not found")
    return review


def check_can_flag(review, account):
    if review.hidden or not review.movie.published:
        raise ApiError(404, "Review not found")
    if review.author_id == account.pk:
        raise ApiError(403, "You can't flag your own review")
    if review.flags.filter(account=account).exists():
        raise ApiError(409, "You already flagged this review")


def add(review, account, reason):
    Flag.objects.create(review=review, account=account, reason=reason)


def queue():
    """Visible reviews with at least one report, the most reported first, then the longest waiting."""
    return (Review.objects.visible()
            .annotate(reports=Count("flags"), since=Min("flags__created_at"))
            .filter(reports__gt=0)
            .select_related("author", "movie")
            .prefetch_related("flags")
            .order_by("-reports", "since", "pk"))


@transaction.atomic
def hide(review):
    if review.hidden:
        raise ApiError(409, "Already hidden")
    review.hidden = True
    review.save(update_fields=["hidden"])
    reporters = Account.objects.filter(flags__review=review).order_by("pk")
    notify.flags_upheld(review, reporters)
    notify.review_hidden(review)


@transaction.atomic
def restore(review):
    if not review.hidden:
        raise ApiError(409, "That review isn't hidden")
    review.hidden = False
    review.save(update_fields=["hidden"])
    review.flags.all().delete()


def dismiss(review):
    """The moderator looked and found nothing wrong."""
    removed, _ = review.flags.all().delete()
    if not removed:
        raise ApiError(409, "That review has no flags")
    return removed
