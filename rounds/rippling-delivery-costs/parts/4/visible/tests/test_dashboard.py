from tracker import DeliveryTracker


def test_totals_follow_every_kind_of_change():
    t = DeliveryTracker()
    t.add_driver("ana", 3600)
    t.record_delivery("ana", 0, 100)
    assert (t.total_cost(), t.unpaid_cost()) == (100, 100)
    t.change_rate("ana", 7200, 0)
    assert (t.total_cost(), t.unpaid_cost()) == (200, 200)
    t.pay_up_to(100)
    assert (t.total_cost(), t.unpaid_cost()) == (200, 0)
