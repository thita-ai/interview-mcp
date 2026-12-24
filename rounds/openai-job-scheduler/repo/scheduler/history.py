"""What ran, when, and how it went."""
from dataclasses import dataclass
from datetime import datetime

LIMIT = 1000


@dataclass(frozen=True)
class Run:
    job_id: str
    name: str
    slot: datetime
    started: datetime
    finished: datetime
    ok: bool
    error: str | None = None


class History:
    def __init__(self):
        self._runs = []

    def add(self, run):
        self._runs.append(run)
        del self._runs[:-LIMIT]

    def for_job(self, job_id):
        return [run for run in self._runs if run.job_id == job_id]

    def failures(self):
        return [run for run in self._runs if not run.ok]
