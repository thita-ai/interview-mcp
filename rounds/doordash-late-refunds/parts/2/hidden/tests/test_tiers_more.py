import pytest

from refunds import handle_late_order
from tests.fakes import World

TIERS = """
START -> LATENESS
LATENESS:on_time -> END
LATENESS:slightly -> PARTIAL_REFUND
LATENESS:very -> IS_DELIVERED
IS_DELIVERED:yes -> FULL_REFUND
IS_DELIVERED:no -> CANCEL_ORDER
CANCEL_ORDER -> FULL_REFUND
PARTIAL_REFUND -> END
FULL_REFUND -> END
"""


@pytest.mark.parametrize("late,paid", [(9, 0), (10, 750), (29, 750), (30, 2500)])
def test_tier_limits(late, paid):
    world = World()
    world.add_order(late=late)
    handle_late_order("o1", world.services, TIERS)
    assert world.paid() == paid


@pytest.mark.parametrize("late,delivered", [(20, False), (45, True), (5, False)])
def test_only_very_late_undelivered_orders_are_cancelled(late, delivered):
    world = World()
    world.add_order(late=late, delivered=delivered)
    handle_late_order("o1", world.services, TIERS)
    assert world.cancelled == []


def test_part_of_a_cent_is_dropped():
    world = World()
    world.add_order(late=15, subtotal=999, fees=100)      # 30% of 1099 is 329.7
    handle_late_order("o1", world.services, TIERS)
    assert world.paid() == 329


@pytest.mark.parametrize("already,paid", [(200, 550), (750, 0), (1500, 0)])
def test_partial_refund_tops_up(already, paid):
    world = World()
    world.add_order(late=15, refunded=already)
    result = handle_late_order("o1", world.services, TIERS)
    assert (world.paid(), result.refunded_cents) == (paid, paid)


def test_an_order_that_gets_later_is_paid_the_rest():
    world = World()
    world.add_order(late=15)
    first = handle_late_order("o1", world.services, TIERS)
    world.etas["o1"] += 25
    second = handle_late_order("o1", world.services, TIERS)
    assert (first.refunded_cents, second.refunded_cents, world.paid()) == (750, 1750, 2500)
    assert second.status == "refunded"
    assert len(world.messages(2)) == 2


def test_two_refund_steps_in_one_run():
    world = World()
    world.add_order(late=30)
    flow = "START -> PARTIAL_REFUND\nPARTIAL_REFUND -> FULL_REFUND\nFULL_REFUND -> END\n"
    result = handle_late_order("o1", world.services, flow)
    assert (world.paid(), result.refunded_cents) == (2500, 2500)


def test_cancel_without_a_refund():
    world = World()
    world.add_order(late=45, delivered=False)
    result = handle_late_order("o1", world.services, "START -> CANCEL_ORDER\nCANCEL_ORDER -> END\n")
    assert (world.cancelled, world.paid(), result.status) == (["o1"], 0, "no_refund")
