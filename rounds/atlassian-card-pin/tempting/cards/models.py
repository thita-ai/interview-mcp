from django.conf import settings
from django.db import models

from customers.models import Account


class Card(models.Model):
    ACTIVE, FROZEN, BLOCKED, REPLACED = "active", "frozen", "blocked", "replaced"

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="cards")
    token = models.CharField(max_length=32, unique=True)  # the processor's name for this card
    last4 = models.CharField(max_length=4)
    pin = models.IntegerField()
    status = models.CharField(max_length=10, default=ACTIVE)
    failed_pin_attempts = models.PositiveSmallIntegerField(default=0)
    pin_changed_at = models.DateTimeField(null=True)
    daily_limit_cents = models.PositiveIntegerField(default=settings.DEFAULT_DAILY_LIMIT_CENTS)
    replaced_by = models.OneToOneField("self", null=True, on_delete=models.SET_NULL, related_name="replaces")


class UsedPin(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="used_pins")
    pin = models.CharField(max_length=4)


class AuditEvent(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="events")
    action = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)
