"""Wires the pieces together: read the feed, apply the rules, send what needs sending."""
from . import feed
from .alerts import AlertBook
from .audit import AuditLog
from .directory import UnknownCustomer
from .dispatcher import Dispatcher
from .history import History
from .outbox import Outbox
from .rules import DEFAULT_RULES, matching


class RiskService:
    def __init__(self, clock, queue, gateway, directory, rules=DEFAULT_RULES):
        self.queue = queue
        self.directory = directory
        self.rules = tuple(rules)
        self.history = History()
        self.alerts = AlertBook(clock)
        self.outbox = Outbox(clock)
        self.audit = AuditLog(clock)
        self.dispatcher = Dispatcher(self.outbox, gateway, directory, self.audit)

    def poll(self):
        """Handle everything waiting on the queue. A message we can't use is noted and dropped, never retried."""
        handled = 0
        for message in self.queue.pull():
            if not feed.wanted(message):
                self.queue.ack(message.get("message_id"))
                continue
            try:
                event = feed.parse(message)
                customer = self.directory.get(event.customer_id)
            except (feed.BadMessage, UnknownCustomer) as error:
                self.audit.record("rejected", message_id=message.get("message_id"), reason=str(error))
                self.queue.ack(message.get("message_id"))
                continue
            self._handle(event, customer)
            self.queue.ack(event.id)
            handled += 1
        return handled

    def _handle(self, event, customer):
        self.history.add(event)
        for rule in matching(self.rules, event, customer, self.history):
            alert = self.alerts.raise_alert(rule, event)
            if alert and customer.channels:
                self.outbox.put(alert, customer.channels)
                self.audit.record("raised", alert_id=alert.id, rule=rule.name, message_id=event.id)

    def send_due(self):
        return self.dispatcher.run_once()

    def tick(self):
        self.poll()
        return self.send_due()
