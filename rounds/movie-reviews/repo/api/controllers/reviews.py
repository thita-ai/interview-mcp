from django.urls import path
from django.utils import timezone

from .. import serializers
from ..http import ApiError, body_of, endpoint
from ..models import Review
from ..pagination import paginate
from ..services import catalogue, flags, throttle

ORDERS = {
    "newest": ("-created_at", "-pk"),
    "highest": ("-rating", "-created_at", "-pk"),
    "lowest": ("rating", "-created_at", "-pk"),
}


def index(request, slug):
    movie = catalogue.find_public(slug)
    order = ORDERS.get(request.GET.get("sort", "newest"))
    if order is None:
        raise ApiError(400, "Sort must be newest, highest or lowest")
    reviews = movie.reviews.visible().select_related("author", "movie").order_by(*order)
    page = paginate(request, reviews)
    return 200, {"reviews": [serializers.review(r) for r in page.items], **page.meta()}


def create(request, slug):
    movie = catalogue.find_public(slug)
    values = serializers.review_values(body_of(request))
    if movie.reviews.filter(author=request.account).exists():
        raise ApiError(409, "You already reviewed this movie")
    throttle.spend(request, throttle.REVIEWS)
    review = Review.objects.create(movie=movie, author=request.account, **values)
    return 201, serializers.review(review)


def own_review(request, review_id):
    review = flags.find_review(review_id)
    if review.author_id != request.account.pk:
        raise ApiError(403, "Not your review")
    return review


def update(request, review_id):
    review = own_review(request, review_id)
    values = serializers.review_changes(body_of(request), review)
    throttle.spend(request, throttle.REVIEWS)
    review.rating, review.text, review.edited_at = values["rating"], values["text"], timezone.now()
    review.save()
    return 200, serializers.review(review)


def delete(request, review_id):
    own_review(request, review_id).delete()
    return 200, {"deleted": review_id}


def flag(request, review_id):
    review = flags.find_review(review_id)
    reason = serializers.required_text(body_of(request), "reason", 200, "Reason")
    flags.check_can_flag(review, request.account)
    throttle.spend(request, throttle.FLAGS)
    flags.add(review, request.account, reason)
    return 201, {"flagged": review.pk}


routes = [
    path("movies/<slug:slug>/reviews", endpoint(GET=index, POST=create), name="movie-reviews"),
    path("reviews/<int:review_id>", endpoint(PATCH=update, DELETE=delete), name="review-detail"),
    path("reviews/<int:review_id>/flag", endpoint(POST=flag), name="review-flag"),
]
