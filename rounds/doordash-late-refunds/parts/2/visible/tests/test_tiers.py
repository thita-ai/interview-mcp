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


@pytest.mark.parametrize("late,paid", [(5, 0), (20, 750), (45, 2500)])
def test_refund_depends_on_how_late(late, paid):
    world = World()
    world.add_order(late=late)
    result = handle_late_order("o1", world.services, TIERS)
    assert (world.paid(), result.refunded_cents) == (paid, paid)


def test_very_late_and_not_delivered_is_cancelled():
    world = World()
    world.add_order(late=45, delivered=False)
    handle_late_order("o1", world.services, TIERS)
    assert (world.cancelled, world.paid()) == (["o1"], 2500)
