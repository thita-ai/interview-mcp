import threading

from refunds import handle_late_order
from refunds.services import Unavailable
from tests.fakes import World
from tests.lookups import watch_lookups

FLOW = "START -> IS_LATE\nIS_LATE:yes -> FULL_REFUND\nIS_LATE:no -> END\nFULL_REFUND -> END\n"
LONG = """
START -> LATENESS
LATENESS:on_time -> END
LATENESS:slightly -> PARTIAL_REFUND
LATENESS:very -> IS_DELIVERED
IS_DELIVERED:yes -> IS_LATE
IS_DELIVERED:no -> CANCEL_ORDER
CANCEL_ORDER -> IS_LATE
IS_LATE:yes -> PARTIAL_REFUND
IS_LATE:no -> END
PARTIAL_REFUND -> FULL_REFUND
FULL_REFUND -> END
"""


def hold_messages(world):
    """The notification service hangs until the returned event is set (or 15 seconds pass)."""
    release = threading.Event()
    send = world.services.notifications.send

    def slow(*args):
        release.wait(15)
        send(*args)

    world.services.notifications.send = slow
    return release


def test_the_answer_does_not_wait_for_the_message():
    world = World()
    world.add_order()
    release = hold_messages(world)
    result = handle_late_order("o1", world.services, FLOW)
    sent_before_answer = list(world.sent)
    release.set()
    assert sent_before_answer == []
    assert result.status == "refunded"
    assert len(world.messages(1)) == 1


def test_a_long_flow_still_looks_things_up_once():
    world = World()
    world.add_order(delivered=False)
    together = watch_lookups(world)
    result = handle_late_order("o1", world.services, LONG)
    assert (result.refunded_cents, world.paid()) == (2500, 2500)
    assert (world.count("get_order"), world.count("get_eta")) == (1, 1)
    assert together.is_set()


def test_a_failed_lookup_side_by_side_still_fails_cleanly():
    world = World()
    world.add_order()
    world.fail("get_eta", *[Unavailable] * 9)
    result = handle_late_order("o1", world.services, FLOW)
    assert (result.status, world.paid()) == ("failed", 0)
