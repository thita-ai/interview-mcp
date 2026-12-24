"""Sliding-window limits on how often an account can do something, kept in the cache."""
import logging
import time
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from ..http import ApiError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Policy:
    name: str
    limit_setting: str
    window_setting: str
    message: str

    @property
    def limit(self):
        return getattr(settings, self.limit_setting)

    @property
    def window(self):
        return getattr(settings, self.window_setting)


REVIEWS = Policy("reviews", "REVIEW_LIMIT", "REVIEW_WINDOW_SECONDS", "Too many reviews, try again in a minute")
FLAGS = Policy("flags", "FLAG_LIMIT", "FLAG_WINDOW_SECONDS", "Too many reports, try again in a minute")


def bucket(request):
    return f"throttle:{request.resolver_match.url_name}:{request.account.pk}"


def recent(key, window, now):
    return [at for at in cache.get(key, []) if now - at < window]


def spend(request, policy):
    """Use up one action, or raise 429 if the account has none left. Call it once nothing else can refuse."""
    key, now = bucket(request), time.time()
    used = recent(key, policy.window, now)
    if len(used) >= policy.limit:
        logger.info("%s limit reached for account %s", policy.name, request.account.pk)
        raise ApiError(429, policy.message)
    cache.set(key, [*used, now], policy.window)
