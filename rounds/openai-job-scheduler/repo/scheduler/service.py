"""The part applications talk to."""
from datetime import timedelta, timezone

from . import recurrence
from .history import History
from .job import FINISHED, Job, Status
from .queue import JobQueue
from .registry import Registry
from .store import MemoryStore
from .worker import Worker


class Scheduler:
    def __init__(self, clock, store=None):
        self.clock = clock
        self.store = store or MemoryStore()
        self.queue = JobQueue()
        self.registry = Registry(clock)
        self.history = History()
        self.worker = Worker(clock, self.store, self.queue, self.registry, self.history)

    def register(self, name, handler):
        self.registry.register(name, handler)

    def submit(self, name, payload=None, *, priority=0, run_at=None, max_attempts=1,
               retry_delay=timedelta(seconds=60), every=None, daily_at=None, tz="UTC"):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if every is not None and every <= timedelta(0):
            raise ValueError("every must be positive")
        if daily_at is not None and (every is not None or run_at is not None):
            raise ValueError("daily_at can't be combined with every or run_at")
        if run_at is not None and run_at.tzinfo is None:
            raise ValueError("run_at needs a timezone")

        if daily_at is not None:
            when = recurrence.first_daily(self.clock.now(), daily_at, tz)
        else:
            when = (run_at or self.clock.now()).astimezone(timezone.utc)

        job = Job(id=self.store.new_id(), name=name, payload=payload, run_at=when, scheduled_for=when,
                  priority=priority, max_attempts=max_attempts, retry_delay=retry_delay, every=every,
                  daily_at=daily_at, tz=tz)
        self.store.save(job)
        self.queue.push(job)
        return job.id

    def cancel(self, job_id):
        job = self.store.get(job_id)
        if job.status in FINISHED:
            return False
        job.status = Status.CANCELLED
        self.store.save(job)
        return True

    def get(self, job_id):
        return self.store.get(job_id)

    def run_due(self):
        return [job_id for job_id in self.queue.pop_due(self.clock.now()) if self.worker.run(job_id)]
