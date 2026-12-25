"""Who our customers are and how they like to hear from us."""
from dataclasses import dataclass

CHANNELS = ("sms", "email")


@dataclass(frozen=True)
class Customer:
    id: str
    name: str
    phone: str = ""
    email: str = ""
    home_country: str = "GB"
    large_amount_minor: int = 50_000      # ask for an alert at or above this
    muted: frozenset = frozenset()        # rule names the customer has switched off

    def address(self, channel):
        return {"sms": self.phone, "email": self.email}[channel]

    @property
    def channels(self):
        return tuple(c for c in CHANNELS if self.address(c))


class UnknownCustomer(KeyError):
    pass


class Directory:
    def __init__(self, customers=()):
        self._customers = {c.id: c for c in customers}

    def add(self, customer):
        self._customers[customer.id] = customer

    def get(self, customer_id):
        try:
            return self._customers[customer_id]
        except KeyError:
            raise UnknownCustomer(customer_id) from None
