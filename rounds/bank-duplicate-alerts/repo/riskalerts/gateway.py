"""The messaging provider. This is their client library, plus a stand-in for their side that we use in tests.

From the provider's guide:

* `send` takes a `key`. A message with a key they have already accepted in the last 24 hours is accepted again
  and not delivered again.
* `GatewayError` means they did not take the message.
* `GatewayTimeout` means we stopped waiting for an answer. They may or may not have taken it.
"""
from datetime import timedelta

REMEMBER = timedelta(hours=24)


class GatewayError(Exception):
    pass


class GatewayTimeout(GatewayError):
    pass


class SimulatedGateway:
    def __init__(self, clock):
        self._clock = clock
        self._keys = {}
        self._faults = []
        self.delivered = []        # (channel, address, text), as the customer would see them

    def fail_next(self, channel, *, timeout=False, delivered=False):
        """Make the next send on a channel fail. `delivered` only makes sense for a timeout."""
        self._faults.append((channel, timeout, delivered and timeout))

    def send(self, channel, address, text, *, key):
        fault = next((f for f in self._faults if f[0] == channel), None)
        if fault:
            self._faults.remove(fault)
            _, timeout, delivered = fault
            if delivered:
                self._accept(channel, address, text, key)
            raise (GatewayTimeout if timeout else GatewayError)(f"{channel} send failed")
        self._accept(channel, address, text, key)

    def _accept(self, channel, address, text, key):
        now = self._clock.now()
        if key in self._keys and now - self._keys[key] < REMEMBER:
            return
        self._keys[key] = now
        self.delivered.append((channel, address, text))

    def received_by(self, address):
        return [text for _, to, text in self.delivered if to == address]
