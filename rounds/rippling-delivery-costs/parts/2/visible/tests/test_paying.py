from tracker import DeliveryTracker


def test_pays_finished_work_once():
    t = DeliveryTracker()
    t.add_driver("ana", 3600)
    t.record_delivery("ana", 0, 100)
    t.record_delivery("ana", 200, 500)
    assert t.pay_up_to(150) == 100
    assert t.unpaid_cost() == 300
    assert t.total_cost() == 400
    assert t.pay_up_to(1000) == 300
    assert t.unpaid_cost() == 0
