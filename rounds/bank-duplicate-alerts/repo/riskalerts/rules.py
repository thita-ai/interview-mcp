"""The risk team's rules. Each one looks at an event and says whether the customer should hear about it."""
from datetime import timedelta

RAPID_WINDOW = timedelta(minutes=10)
RAPID_COUNT = 3


class LargeAmount:
    name = "large_amount"

    def matches(self, event, customer, history):
        return event.amount_minor >= customer.large_amount_minor


class Abroad:
    name = "abroad"

    def matches(self, event, customer, history):
        return event.country != customer.home_country


class RapidSpending:
    """Several payments close together. Told once, when the count is reached, not again for every one after."""
    name = "rapid_spending"

    def matches(self, event, customer, history):
        recent = history.between(customer.id, event.occurred_at - RAPID_WINDOW, event.occurred_at)
        return len(recent) == RAPID_COUNT


DEFAULT_RULES = (LargeAmount(), Abroad(), RapidSpending())


def matching(rules, event, customer, history):
    return [r for r in rules if r.name not in customer.muted and r.matches(event, customer, history)]
