"""A person's notifications. The badge number is read on nearly every page, so it is cached."""
from django.conf import settings
from django.core.cache import cache

from ..models import Notification


def badge_key(account_id):
    return f"inbox:unread:{account_id}"


def messages(account):
    return Notification.objects.filter(account=account).order_by("-created_at", "-pk")


def unread_count(account):
    key = badge_key(account.pk)
    count = cache.get(key)
    if count is None:
        count = messages(account).filter(read=False).count()
        cache.set(key, count, settings.BADGE_CACHE_SECONDS)
    return count


def forget(account_id):
    """Drop the cached badge so the next read counts again."""
    cache.delete(badge_key(account_id))


def mark_all_read(account):
    changed = messages(account).filter(read=False).update(read=True)
    forget(account.pk)
    return changed


def mark_read(notification):
    if not notification.read:
        notification.read = True
        notification.save(update_fields=["read"])
