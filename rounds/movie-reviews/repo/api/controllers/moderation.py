"""Moderator actions. The middleware only lets admins in."""
from django.urls import path

from .. import serializers
from ..http import endpoint
from ..pagination import paginate
from ..services import flags


def queue(request):
    page = paginate(request, flags.queue())
    return 200, {"reviews": [serializers.flagged_review(r) for r in page.items], **page.meta()}


def hide(request, review_id):
    review = flags.find_review(review_id)
    flags.hide(review)
    return 200, serializers.own_review(review)


def restore(request, review_id):
    review = flags.find_review(review_id)
    flags.restore(review)
    return 200, serializers.own_review(review)


def dismiss(request, review_id):
    review = flags.find_review(review_id)
    return 200, {"dismissed": flags.dismiss(review)}


routes = [
    path("moderation/flags", endpoint(GET=queue), name="flag-queue"),
    path("moderation/reviews/<int:review_id>/hide", endpoint(POST=hide), name="review-hide"),
    path("moderation/reviews/<int:review_id>/restore", endpoint(POST=restore), name="review-restore"),
    path("moderation/reviews/<int:review_id>/dismiss", endpoint(POST=dismiss), name="review-dismiss"),
]
