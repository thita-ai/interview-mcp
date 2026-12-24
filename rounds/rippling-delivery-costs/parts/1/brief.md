**Part 1 of 4: drivers, deliveries, total cost.** Read `README.md` for how time and money are written, then build `DeliveryTracker` in `tracker.py`.

- `add_driver(driver_id, hourly_rate)`: registers a driver. Adding an id that already exists is bad input.
- `record_delivery(driver_id, start, end)`: records a finished delivery that ran from `start` to `end`. An unknown driver, or an `end` that is not after `start`, is bad input.
- `total_cost()`: returns what all recorded deliveries cost together.

A delivery costs the driver's hourly rate for exactly the time it took. A driver can carry several deliveries at once, and each is paid in full.

The real round is timed tightly. Agree your design quickly and get something running.
