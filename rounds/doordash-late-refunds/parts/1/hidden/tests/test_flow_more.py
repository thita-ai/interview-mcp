import pytest

from refunds import handle_late_order
from tests.fakes import World

FLOW = """
START -> IS_LATE
IS_LATE:yes -> FULL_REFUND
IS_LATE:no -> END
FULL_REFUND -> END
"""

SHUFFLED = """
# same flow, written in another order

FULL_REFUND -> END
IS_LATE:no -> END
IS_LATE:yes -> FULL_REFUND
START -> IS_LATE
"""


@pytest.mark.parametrize("late,paid", [(-5, 0), (0, 0), (9, 0), (10, 2500), (11, 2500)])
def test_the_late_limit(late, paid):
    world = World()
    world.add_order(late=late)
    handle_late_order("o1", world.services, FLOW)
    assert world.paid() == paid


@pytest.mark.parametrize("late,paid", [(40, 2500), (0, 0)])
def test_line_order_does_not_matter(late, paid):
    world = World()
    world.add_order(late=late)
    handle_late_order("o1", world.services, SHUFFLED)
    assert world.paid() == paid


def test_the_workflow_text_decides_the_path():
    """A goodwill flow that refunds the orders that were NOT late."""
    flow = "START -> IS_LATE\nIS_LATE:yes -> END\nIS_LATE:no -> FULL_REFUND\nFULL_REFUND -> END\n"
    late, early = World(), World()
    late.add_order(late=45)
    early.add_order(late=0)
    handle_late_order("o1", late.services, flow)
    handle_late_order("o1", early.services, flow)
    assert (late.paid(), early.paid()) == (0, 2500)


def test_a_flow_without_a_lateness_check():
    world = World()
    world.add_order(late=0)
    result = handle_late_order("o1", world.services, "START -> FULL_REFUND\nFULL_REFUND -> END\n")
    assert (result.refunded_cents, world.paid()) == (2500, 2500)


@pytest.mark.parametrize("already,paid", [(700, 1800), (2500, 0)])
def test_earlier_refunds_count(already, paid):
    world = World()
    world.add_order(late=30, refunded=already)
    result = handle_late_order("o1", world.services, FLOW)
    assert (world.paid(), result.refunded_cents) == (paid, paid)
    assert result.status == ("refunded" if paid else "no_refund")
    assert len(world.messages(1 if paid else 0)) == (1 if paid else 0)


def test_the_right_order_is_used():
    world = World()
    world.add_order("o1", late=30)
    world.add_order("o2", late=0, subtotal=900)
    world.add_order("o3", late=20, subtotal=1000, fees=100, tip=900)
    for order_id in ("o1", "o2", "o3"):
        handle_late_order(order_id, world.services, FLOW)
    assert [world.paid(o) for o in ("o1", "o2", "o3")] == [2500, 0, 1100]
    assert sorted(m[0] for m in world.messages(2)) == ["c-o1", "c-o3"]
