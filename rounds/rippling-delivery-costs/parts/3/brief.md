**Part 3 of 4: rates change.**

- `change_rate(driver_id, hourly_rate, effective_at)`: from the second `effective_at` on, this driver earns `hourly_rate`. An unknown driver is bad input.
- `rate_at(driver_id, time)`: returns the hourly rate in force for this driver at `time`. An unknown driver is bad input.

The rate given to `add_driver` covers all time before the first change. Each change lasts until the next one by date. Changes can arrive in any order and can be dated in the past. A second change with the same `effective_at` replaces the first.

Every second of a delivery is paid at the rate in force during that second, so a delivery under way when the rate changes is paid partly at each. It is still rounded only once.

A change applies to every unpaid delivery it covers, including ones recorded earlier. A delivery that has been paid keeps the amount it was paid: later changes do not alter it, in `total_cost()` or anywhere else.
