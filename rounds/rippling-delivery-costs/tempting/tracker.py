class DeliveryTracker:
    def __init__(self):
        self.drivers, self.deliveries = {}, []

    def add_driver(self, driver_id, hourly_rate):
        if driver_id in self.drivers:
            raise ValueError("driver exists")
        self.drivers[driver_id] = (hourly_rate, {})

    def rate_at(self, driver_id, time):
        if driver_id not in self.drivers:
            raise ValueError("unknown driver")
        base, changes = self.drivers[driver_id]
        past = [t for t in changes if t <= time]
        return changes[max(past)] if past else base

    def record_delivery(self, driver_id, start, end):
        if driver_id not in self.drivers or end <= start:
            raise ValueError("bad delivery")
        self.deliveries.append([driver_id, start, end, False])

    def _cost(self, delivery):
        driver_id, start, end, _ = delivery
        cuts = sorted({start, end, *(t for t in self.drivers[driver_id][1] if start < t < end)})
        return round(sum((b - a) * self.rate_at(driver_id, a) / 3600 for a, b in zip(cuts, cuts[1:])))

    def total_cost(self):
        return sum(self._cost(d) for d in self.deliveries)

    def unpaid_cost(self):
        return sum(self._cost(d) for d in self.deliveries if not d[3])

    def pay_up_to(self, time):
        paid = 0
        for d in self.deliveries:
            if not d[3] and d[2] <= time:
                d[3] = True
                paid += self._cost(d)
        return paid

    def change_rate(self, driver_id, hourly_rate, effective_at):
        if driver_id not in self.drivers:
            raise ValueError("unknown driver")
        self.drivers[driver_id][1][effective_at] = hourly_rate
