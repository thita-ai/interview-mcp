import threading
import time

import pytest

from refunds import handle_late_order
from refunds.services import NoReply, Unavailable
from tests.fakes import World

FLOW = "START -> IS_LATE\nIS_LATE:yes -> FULL_REFUND\nIS_LATE:no -> END\nFULL_REFUND -> END\n"
PART = "START -> PARTIAL_REFUND\nPARTIAL_REFUND -> END\n"
CANCEL = "START -> CANCEL_ORDER\nCANCEL_ORDER -> FULL_REFUND\nFULL_REFUND -> END\n"


@pytest.fixture(autouse=True)
def note_threads():
    global threads_before
    threads_before = set(threading.enumerate())


def delivered(world, expected):
    """The messages, after background work from this test has had a chance to finish, so a second one shows up too."""
    world.messages(expected)
    end = time.monotonic() + 1
    for thread in threading.enumerate():
        if thread not in threads_before and thread is not threading.current_thread():
            thread.join(max(0, end - time.monotonic()))
    time.sleep(0.2)
    return list(world.sent)


def open_two_at_once(world):
    """The first order read waits a moment for a second one. A design that makes the second run wait its turn is just as good:
    the wait then runs out and both carry on."""
    meet = threading.Barrier(2, timeout=3)
    read = world.services.orders.get_order

    def get_order(order_id):
        order = read(order_id)
        try:
            meet.wait()
        except threading.BrokenBarrierError:
            pass
        return order

    world.services.orders.get_order = get_order


@pytest.mark.parametrize("call", ["get_order", "get_eta", "refund", "cancel", "send"])
@pytest.mark.parametrize("error", [Unavailable, NoReply])
def test_every_call_is_retried(call, error):
    world = World()
    world.add_order(delivered=False)
    world.fail(call, error, error)
    flow = FLOW if call != "cancel" else CANCEL
    result = handle_late_order("o1", world.services, flow)
    assert (result.status, world.paid()) == ("refunded", 2500)
    assert len(delivered(world, 1)) == 1


@pytest.mark.parametrize("call", ["get_order", "get_eta", "refund", "cancel"])
def test_a_service_that_stays_down(call):
    world = World()
    world.add_order(delivered=False)
    world.fail(call, *[Unavailable] * 20)
    result = handle_late_order("o1", world.services, FLOW if call != "cancel" else CANCEL)
    assert (result.status, result.refunded_cents, world.paid()) == ("failed", 0, 0)
    assert world.count(call) <= 3
    assert delivered(world, 0) == []


def test_a_message_that_cannot_be_sent():
    world = World()
    world.add_order()
    world.fail("send", *[Unavailable] * 20)
    result = handle_late_order("o1", world.services, FLOW)
    assert (result.status, result.refunded_cents, world.paid()) == ("refunded", 2500, 2500)
    delivered(world, 0)
    assert world.count("send") <= 3


@pytest.mark.parametrize("flow,owed", [(FLOW, 2500), (PART, 750)])
def test_running_again_after_every_reply_was_lost(flow, owed):
    world = World()
    world.add_order()
    world.fail("refund", NoReply, NoReply, NoReply)
    first = handle_late_order("o1", world.services, flow)
    handle_late_order("o1", world.services, flow)
    assert first.status == "failed"
    assert world.paid() == owed
    assert len(delivered(world, 1)) == 1


@pytest.mark.parametrize("flow,owed", [(FLOW, 2500), (PART, 750)])
def test_running_again_after_payments_was_down(flow, owed):
    world = World()
    world.add_order()
    world.fail("refund", *[Unavailable] * 3)
    handle_late_order("o1", world.services, flow)
    handle_late_order("o1", world.services, flow)
    assert world.paid() == owed
    assert len(delivered(world, 1)) == 1


@pytest.mark.parametrize("flow,owed", [(FLOW, 2500), (PART, 750)])
def test_two_tickets_at_the_same_moment(flow, owed):
    world = World()
    world.add_order()
    open_two_at_once(world)
    threads = [threading.Thread(target=handle_late_order, args=("o1", world.services, flow)) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert not any(t.is_alive() for t in threads)
    assert world.paid() == owed
    assert len(delivered(world, 1)) == 1


def test_the_rest_is_still_paid_after_trouble():
    world = World()
    world.add_order(late=15)
    tiers = "START -> LATENESS\nLATENESS:on_time -> END\nLATENESS:slightly -> PARTIAL_REFUND\nLATENESS:very -> FULL_REFUND\nPARTIAL_REFUND -> END\nFULL_REFUND -> END\n"
    world.fail("refund", NoReply)
    handle_late_order("o1", world.services, tiers)
    world.etas["o1"] += 25
    handle_late_order("o1", world.services, tiers)
    assert world.paid() == 2500
    assert len(delivered(world, 2)) == 2
