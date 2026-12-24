from tracker import DeliveryTracker


def test_a_delivery_across_a_change():
    t = DeliveryTracker()
    t.add_driver("ana", 3600)
    t.change_rate("ana", 7200, 1000)
    assert t.rate_at("ana", 999) == 3600
    assert t.rate_at("ana", 2000) == 7200
    t.record_delivery("ana", 900, 1100)
    assert t.total_cost() == 300
