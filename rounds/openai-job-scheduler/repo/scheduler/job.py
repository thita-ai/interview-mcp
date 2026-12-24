"""A job and the record the store keeps for it."""
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum


class Status(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


FINISHED = (Status.DONE, Status.FAILED, Status.CANCELLED)


@dataclass
class Job:
    id: str
    name: str
    payload: object
    run_at: datetime
    scheduled_for: datetime          # the slot this run belongs to
    priority: int = 0
    status: Status = Status.PENDING
    attempts: int = 0
    max_attempts: int = 1
    retry_delay: timedelta = timedelta(seconds=60)
    every: timedelta | None = None
    daily_at: str | None = None
    tz: str = "UTC"
    last_error: str | None = None

    @property
    def recurring(self):
        return self.every is not None or self.daily_at is not None

    def to_record(self):
        return asdict(self)

    @classmethod
    def from_record(cls, record):
        return cls(**record)
