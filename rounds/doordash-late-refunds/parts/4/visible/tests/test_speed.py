from refunds import handle_late_order
from tests.fakes import World
from tests.lookups import watch_lookups

FLOW = "START -> IS_LATE\nIS_LATE:yes -> FULL_REFUND\nIS_LATE:no -> END\nFULL_REFUND -> END\n"


def test_order_and_eta_lookups():
    world = World()
    world.add_order()
    together = watch_lookups(world)
    handle_late_order("o1", world.services, FLOW)
    assert together.is_set()


def test_calls_made_by_one_run():
    world = World()
    world.add_order()
    handle_late_order("o1", world.services, FLOW)
    assert (world.count("get_order"), world.count("get_eta")) == (1, 1)
