"""Turns models into response bodies, and request bodies into clean values."""
import re

from django.conf import settings

from .http import ApiError
from .services import moderation, ratings
from .services.text import tidy

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


# ---- output

def movie(m):
    return {"slug": m.slug, "title": m.title, "year": m.year, "actors": sorted(a.slug for a in m.actors.all())}


def movie_detail(m, viewer):
    saved = viewer.is_authenticated and viewer.watchlist.filter(movie=m).exists()
    return {**movie(m), **ratings.summary(m), "on_watchlist": saved}


def chart_row(m):
    return {"slug": m.slug, "title": m.title, "average": ratings.rounded(m.average), "reviews": m.count}


def actor(a, viewer):
    following = viewer.is_authenticated and a.followers.filter(pk=viewer.pk).exists()
    return {"slug": a.slug, "name": a.name, "followers": a.followers.count(), "following": following}


def review(r):
    return {"id": r.pk, "movie": r.movie.slug, "author": r.author.username, "rating": r.rating, "text": r.text,
            "edited": r.edited_at is not None}


def own_review(r):
    return {**review(r), "hidden": r.hidden}


def flagged_review(r):
    reasons = [f.reason for f in sorted(r.flags.all(), key=lambda f: (f.created_at, f.pk))]
    return {**review(r), "flags": len(reasons), "reasons": reasons}


def notification(n):
    return {"id": n.pk, "text": n.text, "read": n.read}


# ---- input

def required_text(data, field, limit, label):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"{label} is required")
    value = tidy(value)
    if len(value) > limit:
        raise ApiError(400, f"{label} can be at most {limit} characters")
    return value


def review_values(data):
    """Rating and text for a new or changed review, checked and ready to save."""
    rating = data.get("rating")
    if type(rating) is not int or not 1 <= rating <= 5:
        raise ApiError(400, "Rating must be a whole number from 1 to 5")
    text = required_text(data, "text", settings.MAX_REVIEW_LENGTH, "Text")
    if not moderation.is_clean(text):
        raise ApiError(422, "Review contains a banned word")
    return {"rating": rating, "text": text}


def review_changes(data, current):
    if "rating" not in data and "text" not in data:
        raise ApiError(400, "Send a rating, text or both")
    return review_values({"rating": data.get("rating", current.rating), "text": data.get("text", current.text)})


def slug_value(data, field="slug"):
    value = data.get(field)
    if not isinstance(value, str) or len(value) > 50 or not SLUG.fullmatch(value):
        raise ApiError(400, "Slug must be lower case letters, digits and single hyphens")
    return value


def year_value(data):
    year = data.get("year")
    if type(year) is not int or not 1888 <= year <= 2100:
        raise ApiError(400, "Year must be a whole number from 1888 to 2100")
    return year


def slug_list(data, field):
    value = data.get(field, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ApiError(400, f"{field} must be a list of slugs")
    return sorted(set(value))
