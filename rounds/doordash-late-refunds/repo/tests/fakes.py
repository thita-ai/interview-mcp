"""Fake order, payment and notification services that record what was asked of them."""
import threading
import time
from dataclasses import replace

from refunds.services import KeyConflict, NoReply, Order, Refund, Rejected, Services, Unavailable


class World:
    def __init__(self):
        self.orders, self.etas = {}, {}
        self.refunds = []          # money actually paid: (order_id, amount_cents, key)
        self.sent = []             # messages actually delivered: (customer_id, message, key)
        self.cancelled = []
        self.calls = []            # every call made: (name, arguments)
        self._faults, self._paid_keys, self._message_keys = {}, {}, set()
        self._lock = threading.Lock()
        self.services = Services(_Orders(self), _Payments(self), _Notifications(self))

    def add_order(self, order_id="o1", late=30, subtotal=2000, fees=500, tip=300, refunded=0, delivered=True):
        self.orders[order_id] = Order(order_id, f"c-{order_id}", subtotal, fees, tip, refunded, 600, delivered, False)
        self.etas[order_id] = 600 + late

    def fail(self, name, *errors):
        """The next calls to `name` raise these, one each. NoReply happens after the work is done."""
        self._faults.setdefault(name, []).extend(errors)

    def count(self, name):
        return sum(n == name for n, _ in self.calls)

    def paid(self, order_id="o1"):
        return sum(amount for o, amount, _ in self.refunds if o == order_id)

    def messages(self, expected, seconds=10):
        """Delivered messages, once at least `expected` have arrived."""
        end = time.monotonic() + seconds
        while len(self.sent) < expected and time.monotonic() < end:
            time.sleep(0.01)
        time.sleep(0.05)
        return list(self.sent)

    def _call(self, name, args, work):
        with self._lock:
            self.calls.append((name, args))
            fault = self._faults.get(name) and self._faults[name].pop(0)
        if fault and not issubclass(fault, NoReply):
            raise fault(name)
        with self._lock:
            out = work()
        if fault:
            raise fault(name)
        return out


class _Orders:
    def __init__(self, world):
        self.w = world

    def get_order(self, order_id):
        return self.w._call("get_order", (order_id,), lambda: self.w.orders[order_id])

    def get_eta(self, order_id):
        return self.w._call("get_eta", (order_id,), lambda: self.w.etas[order_id])

    def cancel(self, order_id):
        def work():
            if not self.w.orders[order_id].cancelled:
                self.w.orders[order_id] = replace(self.w.orders[order_id], cancelled=True)
                self.w.cancelled.append(order_id)
        self.w._call("cancel", (order_id,), work)


class _Payments:
    def __init__(self, world):
        self.w = world

    def refund(self, order_id, amount_cents, key):
        def work():
            if key in self.w._paid_keys:
                first_order, refund = self.w._paid_keys[key]
                if (first_order, refund.amount_cents) != (order_id, amount_cents):
                    raise KeyConflict(key)
                return refund
            order = self.w.orders[order_id]
            total = order.refunded_cents + amount_cents
            if not isinstance(amount_cents, int) or amount_cents <= 0 or total > order.subtotal_cents + order.fees_cents:
                raise Rejected(f"cannot refund {amount_cents}")
            self.w.orders[order_id] = replace(order, refunded_cents=total)
            self.w.refunds.append((order_id, amount_cents, key))
            refund = Refund(f"r{len(self.w.refunds)}", amount_cents)
            self.w._paid_keys[key] = (order_id, refund)
            return refund
        return self.w._call("refund", (order_id, amount_cents, key), work)


class _Notifications:
    def __init__(self, world):
        self.w = world

    def send(self, customer_id, message, key):
        def work():
            if key not in self.w._message_keys:
                self.w._message_keys.add(key)
                self.w.sent.append((customer_id, message, key))
        self.w._call("send", (customer_id, message, key), work)
