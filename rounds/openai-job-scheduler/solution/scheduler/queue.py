"""Jobs waiting for their time."""
import heapq
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(order=True)
class Entry:
    run_at: datetime
    job_id: str
    priority: int = field(compare=False, default=0)


class JobQueue:
    def __init__(self):
        self._waiting = []

    def push(self, job):
        heapq.heappush(self._waiting, Entry(job.run_at, job.id, job.priority))

    def pop_due(self, now):
        """Take out everything that is due, in the order it should run."""
        due = []
        while self._waiting and self._waiting[0].run_at <= now:
            due.append(heapq.heappop(self._waiting))
        due.sort(key=lambda entry: (-entry.priority, entry.run_at, int(entry.job_id.rsplit("-", 1)[1])))
        return [entry.job_id for entry in due]

    def __len__(self):
        return len(self._waiting)
