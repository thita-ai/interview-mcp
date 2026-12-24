# scheduler

A small in-process job scheduler. The app registers handlers, submits jobs and calls `run_due()` from its own loop.

User reports are in `BUG_REPORTS.md`. This file says how the scheduler is meant to behave.

    .venv/bin/python -m pytest

## Using it

```python
from scheduler import FakeClock, Scheduler

clock = FakeClock(datetime(2026, 3, 1, 8, 0, tzinfo=timezone.utc))
jobs = Scheduler(clock)
jobs.register("email", send_email)                 # send_email(payload)
job_id = jobs.submit("email", {"to": "a@example.com"}, priority=5, max_attempts=3)
jobs.run_due()
jobs.get(job_id).status                            # Status.DONE
```

All times are timezone-aware `datetime`s. The scheduler reads the time only from the clock it was given, so tests move a
`FakeClock` forward with `clock.advance(timedelta(...))` and never sleep.

## Handlers

A handler is any callable that takes the payload. Plain functions and anything async (an `async def`, or an object or
`functools.partial` wrapping one) are all fine. A run is over only when the handler's work is over, and it failed if that
work raised an exception. `run_due()` itself is an ordinary call, not an async one.

## Submitting

`submit(name, payload=None, *, priority=0, run_at=None, max_attempts=1, retry_delay=timedelta(seconds=60), every=None,
daily_at=None, tz="UTC")` returns the new job's id.

- `run_at` is the earliest time it may run. Left out, it is now.
- `every` (a `timedelta`) repeats the job: at `run_at`, then `run_at + every`, `run_at + 2 * every` and so on.
- `daily_at` (`"HH:MM"`) with `tz` (a name such as `"Europe/London"`) repeats the job every day at that time on the wall
  clock there, starting with the next time that comes, now included. It can't be combined with `every` or `run_at`.

## Running

`run_due()` runs the jobs that are due at the moment it is called, each once, and returns their ids in the order they ran.
Anything that becomes due meanwhile waits for the next call.

Order: higher `priority` first. Equal priority: the one that became due earlier. Still equal: the one submitted first.

## Failure

A run that raises, or a job whose name has no handler, is a failed run. It never stops other jobs from running.

While the job has attempts left (`max_attempts` is the total number of runs), it stays `PENDING` and becomes due again
after `retry_delay`, then twice that, then four times, and so on, counted from when the failed run ended. With no attempts
left it is `FAILED`. `attempts` is the number of runs so far and `last_error` holds the last error.

## Repeating jobs

A repeating job's times are fixed by its schedule, not by when a run starts or ends. Each scheduled time is a slot.
When a slot is over (the run succeeded, or it used up its attempts) the job goes back to `PENDING` with `attempts` at 0,
due at the first slot later than now. Slots that passed in the meantime are skipped, not replayed.

For `daily_at`, if the wall-clock time doesn't exist on some day because the clocks jumped forward, that day's run is one
hour later on the clock. If it happens twice because the clocks went back, the job runs once, at the first.

## Cancelling

`cancel(job_id)` returns `True` for a job that is pending or running and `False` for one that is done, failed or already
cancelled. A cancelled job never starts again. Cancelling a job while it runs lets that run finish, but nothing follows it,
whether it succeeds or fails: the status stays `CANCELLED`, with no retry and no next slot. A handler may call `cancel`,
including on its own job.

## Looking

`get(job_id)` returns a copy of the job: `status`, `attempts`, `run_at` (when it is next due), `last_error` and the rest.
An unknown id raises `UnknownJob`.
