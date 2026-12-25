"""Creates alerts and keeps the record of the ones we have raised."""
from itertools import count

from .models import Alert
from .templates import render


class AlertBook:
    def __init__(self, clock):
        self._clock = clock
        self._numbers = count(1)
        self._raised = {}

    def raise_alert(self, rule, event):
        """Return a new alert, or None if this one has been raised before."""
        text = render(rule.name, event)
        for old in self._raised.values():
            same = old.customer_id == event.customer_id and old.text == text
            if same and (self._clock.now() - old.created_at).total_seconds() < 24 * 3600:
                return None
        key = (rule.name, event.id)
        alert = Alert(
            id=f"al-{next(self._numbers):05d}",
            rule=rule.name,
            customer_id=event.customer_id,
            event_id=event.id,
            text=render(rule.name, event),
            created_at=self._clock.now(),
        )
        self._raised[key] = alert
        return alert

    def for_customer(self, customer_id):
        return [a for a in self._raised.values() if a.customer_id == customer_id]

    def __len__(self):
        return len(self._raised)
