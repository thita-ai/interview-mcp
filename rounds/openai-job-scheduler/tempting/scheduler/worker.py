"""Runs one job and works out what happens to it next."""
import asyncio
import inspect
import logging

from . import recurrence, retry
from .history import Run
from .job import Status

log = logging.getLogger(__name__)


async def _finish(work):
    return await work


class Worker:
    def __init__(self, clock, store, queue, registry, history):
        self.clock = clock
        self.store = store
        self.queue = queue
        self.registry = registry
        self.history = history

    def run(self, job_id):
        """Returns True if the job was run, whatever the outcome."""
        job = self.store.get(job_id)
        if job.status is not Status.PENDING:
            return False

        job.status = Status.RUNNING
        job.attempts += 1
        self.store.save(job)

        started, slot, error = self.clock.now(), job.scheduled_for, None
        try:
            handler = self.registry.get(job.name)
            result = handler(job.payload)
            if inspect.iscoroutine(result) and inspect.iscoroutinefunction(handler):
                asyncio.run(_finish(result))
        except Exception as problem:
            error = f"{type(problem).__name__}: {problem}"
            log.warning("%s (%s) failed: %s", job.id, job.name, error)

        cancelled = self.store.get(job.id).status is Status.CANCELLED
        if cancelled:
            job.status = Status.CANCELLED
            job.last_error = error
        elif error:
            self._failed(job, error)
        else:
            self._succeeded(job)

        self.history.add(Run(job.id, job.name, slot, started, self.clock.now(), error is None, error))
        self.store.save(job)
        if job.status is Status.PENDING:
            self.queue.push(job)
        return True

    def _succeeded(self, job):
        job.last_error = None
        if job.recurring:
            self._move_on(job)
        else:
            job.status = Status.DONE

    def _failed(self, job, error):
        job.last_error = error
        if retry.has_attempts_left(job):
            job.status = Status.PENDING
            job.run_at = retry.next_attempt(job, self.clock.now())
        elif job.recurring:
            self._move_on(job)
        else:
            job.status = Status.FAILED

    def _move_on(self, job):
        job.status = Status.PENDING
        job.attempts = 0
        job.scheduled_for = recurrence.next_slot(job, self.clock.now())
        job.run_at = job.scheduled_for
