from refunds import handle_late_order
from tests.fakes import World

FLOW = """
START -> IS_LATE
IS_LATE:yes -> FULL_REFUND
IS_LATE:no -> END
FULL_REFUND -> END
"""


def test_late_order_is_refunded_in_full():
    world = World()
    world.add_order(late=30)
    result = handle_late_order("o1", world.services, FLOW)
    assert (result.status, result.refunded_cents, world.paid()) == ("refunded", 2500, 2500)
    assert [m[0] for m in world.messages(1)] == ["c-o1"]


def test_on_time_order_gets_nothing():
    world = World()
    world.add_order(late=2)
    result = handle_late_order("o1", world.services, FLOW)
    assert (result.status, result.refunded_cents, world.paid()) == ("no_refund", 0, 0)
    assert world.messages(0) == []
