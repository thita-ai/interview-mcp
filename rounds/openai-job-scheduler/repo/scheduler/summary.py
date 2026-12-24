"""Numbers for the status page."""
from collections import Counter

from .job import Status


def counts(scheduler):
    found = Counter(job.status for job in scheduler.store.all())
    return {status.value: found.get(status, 0) for status in Status}


def upcoming(scheduler, limit=10):
    waiting = [job for job in scheduler.store.all() if job.status is Status.PENDING]
    waiting.sort(key=lambda job: job.run_at)
    return [(job.id, job.name, job.run_at) for job in waiting[:limit]]


def recent_failures(scheduler, limit=10):
    return [(run.job_id, run.name, run.error) for run in scheduler.history.failures()[-limit:]]
