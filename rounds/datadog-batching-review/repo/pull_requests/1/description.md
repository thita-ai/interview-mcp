# Write to the store in batches

Intake falls over at busy times. Each request waits about 25 ms for the store while holding the event loop, so one
instance manages about 40 records a second and requests pile up until health checks fail.

This adds a `BatchProcessor`: the request path puts the record in a buffer and a background thread writes up to 40
at a time.

- Store writes move to a background thread.
- Store errors and turned-away records are retried with backoff (now with jitter).
- The writer's queue holds at most 250 batches.
- New metrics for queue depth and write time.
- `INTAKE_BATCHING=0` switches back to the old processor, which is unchanged.

Load tested in staging with `scripts/loadtest.py`: about 1,500 records a second stored per instance, up from 40.
Unit tests pass.
