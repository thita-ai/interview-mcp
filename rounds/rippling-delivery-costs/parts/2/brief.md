**Part 2 of 4: paying.**

- `pay_up_to(time)`: pays every delivery that is not yet paid and whose `end` is at or before `time`. Returns the amount paid by this call, which may be `0`. A delivery still running at `time` is not paid, not even in part.
- `unpaid_cost()`: returns the cost of the deliveries not yet paid.

A delivery is paid once. It stays part of `total_cost()` after it is paid. Calls can use any time, including one earlier than the last call. A delivery recorded after a payment is unpaid, even if it ended before the time that payment used.
