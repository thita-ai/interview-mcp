from datetime import datetime, timedelta, timezone

from scheduler import FakeClock, Scheduler, Status

START = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)


def make():
    clock = FakeClock(START)
    jobs = Scheduler(clock)
    ran = []
    jobs.register("note", ran.append)
    return clock, jobs, ran


def test_runs_a_job_once():
    _, jobs, ran = make()
    job_id = jobs.submit("note", "a")
    jobs.run_due()
    jobs.run_due()
    assert ran == ["a"]
    assert jobs.get(job_id).status is Status.DONE


def test_higher_priority_goes_first_and_later_jobs_wait():
    clock, jobs, ran = make()
    jobs.submit("note", "low", priority=1)
    jobs.submit("note", "high", priority=9)
    jobs.submit("note", "later", run_at=START + timedelta(hours=1))
    jobs.run_due()
    assert ran == ["high", "low"]
    clock.advance(timedelta(hours=1))
    jobs.run_due()
    assert ran == ["high", "low", "later"]


def test_cancelled_job_does_not_start():
    _, jobs, ran = make()
    job_id = jobs.submit("note", "a")
    assert jobs.cancel(job_id)
    jobs.run_due()
    assert ran == []
