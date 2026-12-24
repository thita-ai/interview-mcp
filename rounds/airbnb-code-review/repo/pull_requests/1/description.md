# Faster door checks, later checkouts, fewer timeout failures

Hosts and support have complaints: doors feel slow, guests can't stay a few hours longer without a new code, and
slow store requests cause errors.

- Door checks are faster: the gateway's code lookup is lighter and cached for a minute. p99 went from 41 ms to
  3 ms in staging.
- The guest's code list also reads at `ONE`.
- New: hosts can extend a stay. The existing code keeps working until the new end.
- Store calls retry on timeout, and the gateway has its own handling for a store that is still slow.
- Cancelling a booking now handles store errors code by code.
- Door history writes are more durable.
- The gateway counts what it answers, for a dashboard.

Tests pass locally.
