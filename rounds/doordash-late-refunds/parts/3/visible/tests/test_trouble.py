from refunds import handle_late_order
from refunds.services import NoReply, Unavailable
from tests.fakes import World

FLOW = "START -> IS_LATE\nIS_LATE:yes -> FULL_REFUND\nIS_LATE:no -> END\nFULL_REFUND -> END\n"


def test_refund_when_the_order_service_has_errors():
    world = World()
    world.add_order()
    world.fail("get_order", Unavailable, Unavailable)
    result = handle_late_order("o1", world.services, FLOW)
    assert (result.status, world.paid()) == ("refunded", 2500)


def test_refund_when_the_payment_service_has_errors():
    world = World()
    world.add_order()
    world.fail("refund", NoReply)
    handle_late_order("o1", world.services, FLOW)
    assert world.paid() == 2500
    assert len(world.messages(1)) == 1


def test_a_second_ticket_for_an_order():
    world = World()
    world.add_order()
    handle_late_order("o1", world.services, FLOW)
    handle_late_order("o1", world.services, FLOW)
    assert world.paid() == 2500
    assert len(world.messages(1)) == 1
