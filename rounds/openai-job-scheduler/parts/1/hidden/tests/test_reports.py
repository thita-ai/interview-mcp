from datetime import datetime, timedelta, timezone

import pytest

from scheduler import FakeClock, Scheduler, Status, UnknownJob

START = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)
MINUTE, HOUR, DAY = timedelta(minutes=1), timedelta(hours=1), timedelta(days=1)


def utc(month, day, hour, minute=0, year=2026):
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


def make(start=START):
    clock = FakeClock(start)
    jobs = Scheduler(clock)
    ran = []
    jobs.register("note", ran.append)
    return clock, jobs, ran


def failing(jobs, times, ran=None):
    """A handler called "flaky" that fails this many times, then works."""
    calls = []

    def handler(payload):
        calls.append(payload)
        if len(calls) <= times:
            raise ConnectionError("storage is down")

    jobs.register("flaky", handler)
    return calls


class TestRetries:
    def test_tries_again_after_the_delay(self):
        clock, jobs, _ = make()
        calls = failing(jobs, 1)
        job_id = jobs.submit("flaky", max_attempts=3, retry_delay=MINUTE)
        jobs.run_due()
        assert jobs.get(job_id).status is Status.PENDING
        clock.advance(MINUTE)
        jobs.run_due()
        assert len(calls) == 2 and jobs.get(job_id).status is Status.DONE

    def test_waits_longer_each_time(self):
        clock, jobs, _ = make()
        calls = failing(jobs, 9)
        job_id = jobs.submit("flaky", max_attempts=3, retry_delay=MINUTE)
        jobs.run_due()
        clock.advance(MINUTE - timedelta(seconds=1))
        jobs.run_due()
        assert len(calls) == 1
        clock.advance(timedelta(seconds=1))
        jobs.run_due()
        clock.advance(MINUTE)
        jobs.run_due()
        assert len(calls) == 2
        clock.advance(MINUTE)
        jobs.run_due()
        job = jobs.get(job_id)
        assert len(calls) == 3 and job.status is Status.FAILED and job.attempts == 3
        clock.advance(DAY)
        jobs.run_due()
        assert len(calls) == 3

    def test_no_delay_still_waits_for_the_next_call(self):
        _, jobs, _ = make()
        calls = failing(jobs, 1)
        jobs.submit("flaky", max_attempts=2, retry_delay=timedelta(0))
        jobs.run_due()
        assert len(calls) == 1
        jobs.run_due()
        assert len(calls) == 2

    def test_a_missing_handler_is_retried_too(self):
        clock, jobs, ran = make()
        job_id = jobs.submit("later", "x", max_attempts=2, retry_delay=MINUTE)
        jobs.submit("note", "other")
        jobs.run_due()
        assert ran == ["other"]
        jobs.register("later", ran.append)
        clock.advance(MINUTE)
        jobs.run_due()
        assert ran == ["other", "x"] and jobs.get(job_id).status is Status.DONE


class TestOrder:
    def test_a_dozen_equal_jobs_run_as_submitted(self):
        _, jobs, ran = make()
        for n in range(1, 13):
            jobs.submit("note", n)
        jobs.run_due()
        assert ran == list(range(1, 13))

    def test_over_a_hundred(self):
        _, jobs, ran = make()
        for n in range(105):
            jobs.submit("note", n, priority=2)
        jobs.run_due()
        assert ran == list(range(105))

    def test_due_earlier_beats_submitted_earlier(self):
        clock, jobs, ran = make()
        jobs.submit("note", "second", run_at=START + 2 * MINUTE)
        jobs.submit("note", "first", run_at=START + MINUTE)
        for n in range(10):
            jobs.submit("note", n, run_at=START + 3 * MINUTE)
        clock.advance(HOUR)
        jobs.run_due()
        assert ran == ["first", "second", *range(10)]


class TestHourly:
    def test_a_slow_run_does_not_move_the_schedule(self):
        clock, jobs, _ = make()
        jobs.register("sync", lambda _: clock.advance(5 * MINUTE))
        job_id = jobs.submit("sync", every=HOUR)
        jobs.run_due()
        assert jobs.get(job_id).run_at == START + HOUR

    def test_a_late_start_does_not_move_it_either(self):
        clock, jobs, ran = make()
        job_id = jobs.submit("note", every=HOUR)
        jobs.run_due()
        clock.advance(HOUR + 7 * MINUTE)
        jobs.run_due()
        assert jobs.get(job_id).run_at == START + 2 * HOUR

    def test_missed_slots_are_skipped(self):
        clock, jobs, ran = make()
        job_id = jobs.submit("note", "tick", every=HOUR)
        jobs.run_due()
        clock.advance(5 * HOUR + 20 * MINUTE)
        jobs.run_due()
        jobs.run_due()
        assert len(ran) == 2
        assert jobs.get(job_id).run_at == START + 6 * HOUR

    def test_a_retry_keeps_the_schedule(self):
        clock, jobs, _ = make()
        failing(jobs, 1)
        job_id = jobs.submit("flaky", every=HOUR, max_attempts=2, retry_delay=10 * MINUTE)
        jobs.run_due()
        clock.advance(10 * MINUTE)
        jobs.run_due()
        job = jobs.get(job_id)
        assert job.status is Status.PENDING and job.attempts == 0 and job.run_at == START + HOUR

    def test_running_out_of_attempts_moves_to_the_next_slot(self):
        clock, jobs, _ = make()
        calls = failing(jobs, 1)
        job_id = jobs.submit("flaky", every=HOUR)
        clock.advance(2 * MINUTE)
        jobs.run_due()
        assert jobs.get(job_id).run_at == START + HOUR
        clock.advance(HOUR)
        jobs.run_due()
        assert len(calls) == 2


class TestDaily:
    def run_at_each(self, jobs, clock, job_id, count):
        times = []
        for _ in range(count):
            when = jobs.get(job_id).run_at
            times.append(when)
            clock.advance(when - clock.now())
            jobs.run_due()
        return times

    def test_stays_at_nine_when_the_clocks_go_forward(self):
        clock, jobs, _ = make(utc(3, 27, 12))
        job_id = jobs.submit("note", daily_at="09:00", tz="Europe/London")
        assert self.run_at_each(jobs, clock, job_id, 3) == [utc(3, 28, 9), utc(3, 29, 8), utc(3, 30, 8)]

    def test_stays_at_nine_when_the_clocks_go_back(self):
        clock, jobs, _ = make(utc(10, 31, 0))
        job_id = jobs.submit("note", daily_at="09:00", tz="America/New_York")
        assert self.run_at_each(jobs, clock, job_id, 3) == [utc(10, 31, 13), utc(11, 1, 14), utc(11, 2, 14)]

    def test_a_time_that_is_skipped_for_one_day(self):
        clock, jobs, _ = make(utc(3, 28, 0))
        job_id = jobs.submit("note", daily_at="01:30", tz="Europe/London")
        expected = [utc(3, 28, 1, 30), utc(3, 29, 1, 30), utc(3, 30, 0, 30)]
        assert self.run_at_each(jobs, clock, job_id, 3) == expected

    def test_a_time_that_happens_twice(self):
        clock, jobs, ran = make(utc(10, 24, 12))
        job_id = jobs.submit("note", daily_at="01:30", tz="Europe/London")
        clock.advance(jobs.get(job_id).run_at - clock.now())
        assert clock.now() == utc(10, 25, 0, 30)
        jobs.run_due()
        clock.advance(HOUR)
        jobs.run_due()
        assert len(ran) == 1 and jobs.get(job_id).run_at == utc(10, 26, 1, 30)

    def test_days_missed_over_a_clock_change(self):
        clock, jobs, ran = make(utc(3, 27, 8))
        job_id = jobs.submit("note", daily_at="09:00", tz="Europe/London")
        clock.advance(4 * DAY + 12 * HOUR)
        jobs.run_due()
        assert len(ran) == 1 and jobs.get(job_id).run_at == utc(4, 1, 8)


def cancels_itself(fail=False, **options):
    clock, jobs, _ = make()
    calls, me = [], []

    def handler(_):
        calls.append(1)
        assert jobs.cancel(me[0]) is True
        if fail:
            raise RuntimeError("stopped half way")

    jobs.register("long", handler)
    me.append(jobs.submit("long", **options))
    jobs.run_due()
    clock.advance(3 * DAY)
    jobs.run_due()
    return jobs.get(me[0]), calls


class TestCancel:
    def test_a_running_job_stays_cancelled(self):
        job, calls = cancels_itself()
        assert job.status is Status.CANCELLED and len(calls) == 1

    def test_a_repeating_job_does_not_come_back(self):
        job, calls = cancels_itself(every=HOUR)
        assert job.status is Status.CANCELLED and len(calls) == 1

    def test_a_daily_job_does_not_come_back(self):
        job, calls = cancels_itself(daily_at="08:00")
        assert job.status is Status.CANCELLED and len(calls) == 1

    def test_no_retry_after_cancelling(self):
        job, calls = cancels_itself(fail=True, max_attempts=3)
        assert job.status is Status.CANCELLED and len(calls) == 1

    def test_cancelling_a_job_waiting_in_the_same_batch(self):
        _, jobs, ran = make()
        victim = []
        jobs.register("stop-it", lambda _: jobs.cancel(victim[0]))
        jobs.submit("stop-it", priority=5)
        victim.append(jobs.submit("note", "never", every=HOUR))
        jobs.run_due()
        assert ran == [] and jobs.get(victim[0]).status is Status.CANCELLED


class TestBasics:
    def test_cancel_says_no_to_a_finished_job(self):
        _, jobs, _ = make()
        job_id = jobs.submit("note")
        jobs.run_due()
        assert jobs.cancel(job_id) is False and jobs.get(job_id).status is Status.DONE

    def test_unknown_job(self):
        _, jobs, _ = make()
        with pytest.raises(UnknownJob):
            jobs.get("nothing")

    def test_work_added_during_a_run_waits(self):
        _, jobs, ran = make()
        jobs.register("more", lambda _: jobs.submit("note", "child", priority=10))
        jobs.submit("more")
        jobs.run_due()
        assert ran == []
        jobs.run_due()
        assert ran == ["child"]

    def test_returns_the_ids_it_ran(self):
        _, jobs, _ = make()
        low, high = jobs.submit("note"), jobs.submit("note", priority=1)
        assert jobs.run_due() == [high, low]
