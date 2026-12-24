from tracker import DeliveryTracker


def test_adds_up_two_drivers():
    t = DeliveryTracker()
    t.add_driver("ana", 3000)
    t.add_driver("ben", 1800)
    t.record_delivery("ana", 0, 3600)
    t.record_delivery("ben", 100, 1900)
    assert t.total_cost() == 3900


def test_nothing_recorded_costs_nothing():
    t = DeliveryTracker()
    t.add_driver("ana", 3000)
    assert t.total_cost() == 0
