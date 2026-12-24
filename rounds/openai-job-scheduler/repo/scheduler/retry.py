"""How long to wait before trying a failed job again."""

MAX_DOUBLINGS = 10


def has_attempts_left(job):
    return job.attempts < job.max_attempts


def next_attempt(job, now):
    doublings = min(job.attempts - 1, MAX_DOUBLINGS)
    return now + job.retry_delay * (2 ** doublings)
