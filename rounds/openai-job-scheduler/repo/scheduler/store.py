"""Keeps jobs. Everything goes in and out as a copy, the way it would with a database."""
import copy

from .errors import UnknownJob
from .job import Job


class MemoryStore:
    def __init__(self):
        self._records = {}
        self._issued = 0

    def new_id(self):
        self._issued += 1
        return f"job-{self._issued}"

    def save(self, job):
        self._records[job.id] = copy.deepcopy(job.to_record())

    def get(self, job_id):
        try:
            record = self._records[job_id]
        except KeyError:
            raise UnknownJob(job_id) from None
        return Job.from_record(copy.deepcopy(record))

    def all(self):
        return [self.get(job_id) for job_id in self._records]
