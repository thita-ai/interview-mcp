from django.db import transaction

from bank.http import ApiError
from cards import processor
from cards.models import AuditEvent, Card
from cards.services import issuing, notices


def set_frozen(card, frozen):
    allowed = (Card.ACTIVE, Card.FROZEN)
    if card.status not in allowed:
        raise ApiError(409, f"Card is {card.status}")
    card.status = Card.FROZEN if frozen else Card.ACTIVE
    card.save(update_fields=["status"])
    AuditEvent.objects.create(card=card, action="frozen" if frozen else "unfrozen")


@transaction.atomic
def replace(card):
    """A lost or worn card. The new one keeps the PIN, so the customer has nothing to relearn."""
    if card.status == Card.REPLACED:
        raise ApiError(409, "Card is replaced")
    new = Card.objects.create(account=card.account, token=issuing.new_token(), last4=issuing.new_last4(), pin=card.pin, earlier_pins=card.earlier_pins,
                              daily_limit_cents=card.daily_limit_cents)
    card.status, card.replaced_by = Card.REPLACED, new
    card.save(update_fields=["status", "replaced_by"])
    processor.load_pin(new.token, new.pin)
    AuditEvent.objects.create(card=new, action="issued_replacement")
    notices.card_replaced(card, new)
    return new
