"""What a signed-in person sees about themselves."""
from django.urls import path

from .. import serializers
from ..http import endpoint
from ..pagination import paginate
from ..services import inbox


def me(request):
    account = request.account
    return 200, {
        "username": account.username,
        "unread": inbox.unread_count(account),
        "watchlist": account.watchlist.filter(movie__published=True).count(),
        "reviews": account.reviews.count(),
        "following": sorted(account.following.values_list("slug", flat=True)),
    }


def my_reviews(request):
    reviews = request.account.reviews.select_related("author", "movie").newest_first()
    page = paginate(request, reviews)
    return 200, {"reviews": [serializers.own_review(r) for r in page.items], **page.meta()}


routes = [
    path("me", endpoint(GET=me), name="me"),
    path("me/reviews", endpoint(GET=my_reviews), name="my-reviews"),
]
