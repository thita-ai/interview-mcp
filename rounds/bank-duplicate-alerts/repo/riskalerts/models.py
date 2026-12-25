"""The records that move through the pipeline."""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Event:
    """Something that happened on a customer's account, as the feed told us."""
    id: str
    txn_id: str
    customer_id: str
    amount_minor: int          # pence
    currency: str
    merchant: str
    country: str
    occurred_at: datetime

    @property
    def amount(self):
        return f"{self.amount_minor / 100:,.2f} {self.currency}"


@dataclass(frozen=True)
class Alert:
    id: str
    rule: str
    customer_id: str
    event_id: str
    text: str
    created_at: datetime


@dataclass
class Entry:
    """An alert waiting in the outbox, or one that has left it."""
    alert: Alert
    channels: tuple
    next_try_at: datetime
    attempts: int = 0
    state: str = "waiting"     # waiting, sent, gave_up
    errors: list = field(default_factory=list)
