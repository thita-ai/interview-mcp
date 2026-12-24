from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Notification
from .services import inbox


@receiver(post_save, sender=Notification)
@receiver(post_delete, sender=Notification)
def notification_changed(sender, instance, **kwargs):
    inbox.forget(instance.account_id)
