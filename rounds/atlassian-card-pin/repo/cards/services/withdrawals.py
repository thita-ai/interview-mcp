from datetime import timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from bank.http import ApiError
from cards.models import Card
from cards.services import pins
from customers.models import Account, Entry

PREFIX = "Cash withdrawal, card "


def spent_today(card):
    since = timezone.now() - timedelta(hours=24)
    total = Entry.objects.filter(account_id=card.account_id, description__startswith=PREFIX, created_at__gte=since).aggregate(Sum("amount_cents"))
    return -(total["amount_cents__sum"] or 0)


def withdraw(card, pin, amount):
    """In-app cash code: the customer keys in the PIN and collects the cash at a partner shop."""
    if card.status != Card.ACTIVE:
        raise ApiError(409, f"Card is {card.status}")
    if type(amount) is not int or amount <= 0:
        raise ApiError(400, "amount_cents must be a positive whole number")

    ok = str(pin).isdigit() and int(pin) == card.pin
    pins.record_try(card, ok)
    if not ok:
        raise ApiError(403, "Wrong PIN")

    with transaction.atomic():
        account = Account.objects.select_for_update().get(id=card.account_id)
        if spent_today(card) + amount > card.daily_limit_cents:
            raise ApiError(409, "Over the daily limit")
        if amount > account.balance_cents:
            raise ApiError(409, "Not enough money")
        account.balance_cents -= amount
        account.save(update_fields=["balance_cents"])
        card.account = account
        return Entry.objects.create(account=account, amount_cents=-amount, description=PREFIX + card.last4)
