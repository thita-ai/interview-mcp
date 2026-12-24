import threading
import time
import weakref
from concurrent.futures import ThreadPoolExecutor

from .nodes import STEPS
from .results import Result
from .services import NoReply, Rejected, ServiceError, Unavailable

ATTEMPTS = 3
# Refunds that were asked for and not answered: {services: {order_id: (refunded before, amount, key)}}
UNANSWERED = weakref.WeakKeyDictionary()


def retry(call, *args):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call(*args)
        except (Unavailable, NoReply):
            if attempt == ATTEMPTS:
                raise
            time.sleep(0.02 * attempt)


class Run:
    def __init__(self, services, order_id):
        self.services, self.order_id, self.paid = services, order_id, 0
        pool = ThreadPoolExecutor(2)
        self._order = pool.submit(retry, services.orders.get_order, order_id)
        self._eta = pool.submit(retry, services.orders.get_eta, order_id)
        pool.shutdown(wait=True)

    def order(self):
        return self._order.result()

    def eta(self):
        return self._eta.result()

    def cancel(self):
        retry(self.services.orders.cancel, self.order_id)

    def settle(self, waiting):
        """An earlier run paid, or tried to, and never heard. If money moved, the same key returns that refund."""
        order = self.order()
        before, amount, key = waiting.get(self.order_id, (None, None, None))
        if key is None or order.refunded_cents <= before:
            return
        try:
            refund = retry(self.services.payments.refund, self.order_id, amount, key)
        except Rejected:
            refund = None                       # somebody else's money moved, not ours
        waiting.pop(self.order_id, None)
        if refund:
            self.tell(order.customer_id, refund)

    def tell(self, customer_id, refund):
        threading.Thread(target=self._tell, args=(customer_id, refund)).start()

    def refund_up_to(self, percent):
        waiting = UNANSWERED.setdefault(self.services, {})
        self.settle(waiting)
        order = self.order()
        level = (order.subtotal_cents + order.fees_cents) * percent // 100
        owed = level - order.refunded_cents - self.paid
        if owed <= 0:
            return
        # The same key for the same level, so another run for this order can't pay it twice.
        key = f"late:{self.order_id}:{level}"
        waiting[self.order_id] = (order.refunded_cents + self.paid, owed, key)
        refund = retry(self.services.payments.refund, self.order_id, owed, key)
        waiting.pop(self.order_id, None)
        self.paid += owed
        self.tell(order.customer_id, refund)

    def _tell(self, customer_id, refund):
        try:
            retry(self.services.notifications.send, customer_id,
                  f"We refunded {refund.amount_cents / 100:.2f} for your late order.", f"refund:{refund.id}")
        except ServiceError:
            pass


class WorkflowEngine:
    def __init__(self, services):
        self.services = services

    def run(self, workflow, order_id):
        run = Run(self.services, order_id)
        step = "START"
        try:
            while step != "END":
                step = workflow.next(step, STEPS[step](run))
        except ServiceError:
            return Result("failed", run.paid)
        return Result("refunded" if run.paid else "no_refund", run.paid)
