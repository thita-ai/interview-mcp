import secrets

from cards import processor
from cards.models import AuditEvent, Card


def new_token():
    return "crd_" + secrets.token_hex(12)


def new_last4():
    return f"{secrets.randbelow(10_000):04d}"


def issue(account):
    pin = f"{secrets.randbelow(10_000):04d}"
    card = Card.objects.create(account=account, token=new_token(), last4=new_last4(), pin=pin)
    processor.load_pin(card.token, card.pin)
    AuditEvent.objects.create(card=card, action="issued")
    return card
