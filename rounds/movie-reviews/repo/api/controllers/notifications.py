from django.urls import path

from .. import serializers
from ..http import ApiError, endpoint
from ..pagination import paginate
from ..services import inbox


def index(request):
    page = paginate(request, inbox.messages(request.account))
    return 200, {"unread": inbox.unread_count(request.account),
                 "notifications": [serializers.notification(n) for n in page.items],
                 **page.meta()}


def read_all(request):
    return 200, {"marked": inbox.mark_all_read(request.account)}


def read_one(request, notification_id):
    notification = inbox.messages(request.account).filter(pk=notification_id).first()
    if notification is None:
        raise ApiError(404, "Notification not found")
    inbox.mark_read(notification)
    return 200, serializers.notification(notification)


routes = [
    path("notifications", endpoint(GET=index), name="notifications"),
    path("notifications/read", endpoint(POST=read_all), name="notifications-read"),
    path("notifications/<int:notification_id>/read", endpoint(POST=read_one), name="notification-read"),
]
