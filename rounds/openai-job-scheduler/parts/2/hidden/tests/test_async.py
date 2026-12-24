import asyncio
import functools
from datetime import datetime, timedelta, timezone

from scheduler import FakeClock, Scheduler, Status

START = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc)
MINUTE = timedelta(minutes=1)


def make():
    clock = FakeClock(START)
    return clock, Scheduler(clock), []


async def post(sent, payload):
    await asyncio.sleep(0)
    sent.append(payload)


class TestWebhooks:
    def test_the_work_is_done_when_the_job_is(self):
        _, jobs, sent = make()

        async def hook(payload):
            await post(sent, payload)

        jobs.register("hook", hook)
        ids = [jobs.submit("hook", n) for n in range(3)]
        jobs.run_due()
        assert sent == [0, 1, 2]
        assert all(jobs.get(i).status is Status.DONE for i in ids)

    def test_a_failure_is_retried(self):
        clock, jobs, sent = make()

        async def hook(payload):
            await asyncio.sleep(0)
            sent.append(payload)
            if len(sent) == 1:
                raise ConnectionError("partner is down")

        jobs.register("hook", hook)
        job_id = jobs.submit("hook", "x", max_attempts=2, retry_delay=MINUTE)
        jobs.run_due()
        job = jobs.get(job_id)
        assert job.status is Status.PENDING and "partner is down" in job.last_error
        clock.advance(MINUTE)
        jobs.run_due()
        assert sent == ["x", "x"] and jobs.get(job_id).status is Status.DONE

    def test_partial(self):
        _, jobs, sent = make()
        jobs.register("hook", functools.partial(post, sent))
        jobs.submit("hook", "p")
        jobs.run_due()
        assert sent == ["p"]

    def test_object_with_async_call(self):
        _, jobs, sent = make()

        class Sender:
            async def __call__(self, payload):
                await post(sent, payload)

        jobs.register("hook", Sender())
        jobs.submit("hook", "o")
        jobs.run_due()
        assert sent == ["o"]

    def test_cancelled_while_waiting_on_the_network(self):
        clock, jobs, sent = make()
        me = []

        async def hook(_):
            await asyncio.sleep(0)
            jobs.cancel(me[0])
            sent.append("finished")

        jobs.register("hook", hook)
        me.append(jobs.submit("hook", every=MINUTE))
        jobs.run_due()
        clock.advance(10 * MINUTE)
        jobs.run_due()
        assert sent == ["finished"] and jobs.get(me[0]).status is Status.CANCELLED
