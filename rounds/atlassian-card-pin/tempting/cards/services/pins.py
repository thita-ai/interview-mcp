from django.conf import settings
from django.utils import timezone

from bank.http import ApiError
from cards import processor
from cards.models import AuditEvent, Card
from cards.services import notices


def change_pin(card, new_pin):
    if card.status in (Card.FROZEN, Card.REPLACED):
        raise ApiError(409, f"Card is {card.status}")

    # A new PIN is also how a customer gets a blocked card back.
    card.failed_pin_attempts = 0
    if card.status == Card.BLOCKED:
        card.status = Card.ACTIVE
    card.save(update_fields=["failed_pin_attempts", "status"])

    if len(set(new_pin)) != 4:
        raise ApiError(400, "No repeated digits")
    if new_pin in [u.pin for u in card.used_pins.order_by("-id")[:3]]:
        raise ApiError(409, "Used recently")
    card.used_pins.create(pin=new_pin)
    card.pin = int(new_pin)
    card.pin_changed_at = timezone.now()
    card.save(update_fields=["pin", "pin_changed_at"])

    processor.load_pin(card.token, str(card.pin))
    AuditEvent.objects.create(card=card, action="pin_changed")
    notices.pin_changed(card)


def check_pin(card, pin):
    """Used by the app before it shows card details. Wrong tries count towards the block."""
    if card.status != Card.ACTIVE:
        raise ApiError(409, f"Card is {card.status}")
    try:
        ok = int(pin) == card.pin
    except (TypeError, ValueError):
        ok = False
    record_try(card, ok)
    return ok


def record_try(card, ok):
    card.failed_pin_attempts = 0 if ok else card.failed_pin_attempts + 1
    if card.failed_pin_attempts >= settings.MAX_PIN_ATTEMPTS:
        card.status = Card.BLOCKED
        notices.card_blocked(card)
    card.save(update_fields=["failed_pin_attempts", "status"])
