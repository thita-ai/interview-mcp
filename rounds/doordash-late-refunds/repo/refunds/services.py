"""The services a refund run talks to. In production these are HTTP clients. The tests pass in fakes."""
from dataclasses import dataclass
from typing import Protocol


class ServiceError(Exception):
    pass


class Unavailable(ServiceError):
    """The service did nothing."""


class NoReply(ServiceError):
    """No answer came back. The request may or may not have happened."""


class KeyConflict(ServiceError):
    """This key was already used for a different refund."""


class Rejected(ServiceError):
    """The service refused the request."""


@dataclass(frozen=True)
class Order:
    id: str
    customer_id: str
    subtotal_cents: int
    fees_cents: int
    tip_cents: int
    refunded_cents: int
    promised_minute: int
    delivered: bool
    cancelled: bool


@dataclass(frozen=True)
class Refund:
    id: str
    amount_cents: int


class Orders(Protocol):
    def get_order(self, order_id: str) -> Order: ...

    def get_eta(self, order_id: str) -> int: ...

    def cancel(self, order_id: str) -> None: ...


class Payments(Protocol):
    def refund(self, order_id: str, amount_cents: int, key: str) -> Refund: ...


class Notifications(Protocol):
    def send(self, customer_id: str, message: str, key: str) -> None: ...


@dataclass(frozen=True)
class Services:
    orders: Orders
    payments: Payments
    notifications: Notifications
