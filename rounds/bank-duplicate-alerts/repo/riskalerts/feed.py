"""Turns raw queue messages into events. The core banking system decides the shape of these."""
from datetime import datetime

from .models import Event

WANTED = {"card.purchase", "transfer.out"}
NEEDED = ("message_id", "txn_id", "customer_id", "amount_minor", "occurred_at")


class BadMessage(ValueError):
    pass


def wanted(message):
    return message.get("type") in WANTED


def parse(message):
    missing = [name for name in NEEDED if message.get(name) in (None, "")]
    if missing:
        raise BadMessage(f"message is missing {', '.join(missing)}")
    amount = message["amount_minor"]
    if not isinstance(amount, int) or amount <= 0:
        raise BadMessage("amount_minor must be a positive whole number")
    return Event(
        id=message["message_id"],
        txn_id=message["txn_id"],
        customer_id=message["customer_id"],
        amount_minor=amount,
        currency=message.get("currency", "GBP"),
        merchant=" ".join(message.get("merchant", "unknown").split()),
        country=message.get("country", "GB").upper(),
        occurred_at=datetime.fromisoformat(message["occurred_at"].replace("Z", "+00:00")),
    )
