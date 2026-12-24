"""Delivery costs for a fleet of drivers.

Money is whole cents. A rate is cents per hour, so seconds * rate is exact in integers and only the final division rounds.
"""
import heapq
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field

HOUR = 3600


@dataclass
class Delivery:
    start: int
    end: int
    cost: int = 0
    paid: bool = False


@dataclass
class Driver:
    base_rate: int
    change_times: list = field(default_factory=list)  # sorted
    changes: dict = field(default_factory=dict)  # effective_at -> rate
    unpaid: set = field(default_factory=set)  # delivery numbers

    def rate_at(self, time):
        i = bisect_right(self.change_times, time)
        return self.changes[self.change_times[i - 1]] if i else self.base_rate

    def cost(self, start, end):
        owed, at, rate = 0, start, self.rate_at(start)
        for change in self.change_times[bisect_right(self.change_times, start):bisect_left(self.change_times, end)]:
            owed += (change - at) * rate
            at, rate = change, self.changes[change]
        owed += (end - at) * rate
        return (owed + HOUR // 2) // HOUR


class DeliveryTracker:
    def __init__(self):
        self._drivers = {}
        self._deliveries = []
        self._due = []  # heap of (end, delivery number), unpaid only
        self._total = 0
        self._unpaid = 0

    def add_driver(self, driver_id, hourly_rate):
        if driver_id in self._drivers:
            raise ValueError(f"driver {driver_id!r} already exists")
        self._drivers[driver_id] = Driver(hourly_rate)

    def record_delivery(self, driver_id, start, end):
        driver = self._driver(driver_id)
        if end <= start:
            raise ValueError("a delivery must end after it starts")
        delivery = Delivery(start, end, driver.cost(start, end))
        number = len(self._deliveries)
        self._deliveries.append(delivery)
        driver.unpaid.add(number)
        heapq.heappush(self._due, (end, number, driver_id))
        self._total += delivery.cost
        self._unpaid += delivery.cost

    def total_cost(self):
        return self._total

    def unpaid_cost(self):
        return self._unpaid

    def pay_up_to(self, time):
        paid = 0
        while self._due and self._due[0][0] <= time:
            _, number, driver_id = heapq.heappop(self._due)
            delivery = self._deliveries[number]
            delivery.paid = True
            self._drivers[driver_id].unpaid.discard(number)
            paid += delivery.cost
        self._unpaid -= paid
        return paid

    def change_rate(self, driver_id, hourly_rate, effective_at):
        driver = self._driver(driver_id)
        if effective_at not in driver.changes:
            driver.change_times.insert(bisect_left(driver.change_times, effective_at), effective_at)
        driver.changes[effective_at] = hourly_rate
        for number in driver.unpaid:
            delivery = self._deliveries[number]
            if delivery.end > effective_at:
                difference = driver.cost(delivery.start, delivery.end) - delivery.cost
                delivery.cost += difference
                self._total += difference
                self._unpaid += difference

    def rate_at(self, driver_id, time):
        return self._driver(driver_id).rate_at(time)

    def _driver(self, driver_id):
        if driver_id not in self._drivers:
            raise ValueError(f"unknown driver {driver_id!r}")
        return self._drivers[driver_id]
