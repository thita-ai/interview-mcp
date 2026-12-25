"""Takes due alerts from the outbox and hands them to the provider."""
from .gateway import GatewayError, GatewayTimeout


class Dispatcher:
    def __init__(self, outbox, gateway, directory, audit):
        self._outbox = outbox
        self._gateway = gateway
        self._directory = directory
        self._audit = audit
        self._done = set()

    def run_once(self):
        """One pass over everything that is due. Returns how many entries were finished."""
        finished = 0
        for entry in self._outbox.due():
            if self._deliver(entry):
                finished += 1
        return finished

    def _deliver(self, entry):
        alert = entry.alert
        customer = self._directory.get(alert.customer_id)
        try:
            for channel in entry.channels:
                if (alert.id, channel) in self._done:
                    continue
                try:
                    self._gateway.send(
                        channel,
                        customer.address(channel),
                        alert.text,
                        key=f"{alert.id}:{channel}:{entry.attempts}",
                    )
                except GatewayTimeout:
                    self._audit.record("slow", alert_id=alert.id, channel=channel)
                self._done.add((alert.id, channel))
                self._audit.record("sent", alert_id=alert.id, channel=channel)
        except GatewayError as error:
            self._audit.record("send_failed", alert_id=alert.id, error=str(error))
            self._outbox.failed(entry, error)
            return False
        self._outbox.sent(entry)
        return True
