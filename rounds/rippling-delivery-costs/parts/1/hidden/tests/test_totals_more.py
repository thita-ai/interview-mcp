import pytest

from tracker import DeliveryTracker


def fleet(**rates):
    t = DeliveryTracker()
    for name, rate in rates.items():
        t.add_driver(name, rate)
    return t


class TestTotals:
    def test_overlapping_deliveries_are_each_paid(self):
        t = fleet(ana=3600)
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ana", 50, 150)
        assert t.total_cost() == 300

    def test_real_timestamps_and_long_days(self):
        t = fleet(ana=2500)
        t.record_delivery("ana", 1_800_000_000, 1_800_000_000 + 30 * 3600)
        assert t.total_cost() == 75_000
        assert type(t.total_cost()) is int


class TestRounding:
    def test_half_a_cent_goes_up(self):
        t = fleet(ana=1001, ben=1003)
        t.record_delivery("ana", 0, 1800)
        assert t.total_cost() == 501
        t.record_delivery("ben", 0, 1800)
        assert t.total_cost() == 1003

    def test_each_delivery_is_rounded_on_its_own(self):
        t = fleet(ana=1440)
        for start in range(5):
            t.record_delivery("ana", start, start + 1)
        assert t.total_cost() == 0
        for start in range(5):
            t.record_delivery("ana", start, start + 2)
        assert t.total_cost() == 5

    def test_very_large_amounts_stay_exact(self):
        t = fleet(ana=999_999_999)
        t.record_delivery("ana", 0, 36_000_000_001)
        assert t.total_cost() == 9_999_999_990_000_000 + 277_778


class TestInput:
    def test_unknown_driver(self):
        t = fleet(ana=1000)
        with pytest.raises(ValueError):
            t.record_delivery("zed", 0, 10)
        assert t.total_cost() == 0

    def test_end_must_be_after_start(self):
        t = fleet(ana=3600)
        for start, end in ((10, 10), (10, 9)):
            with pytest.raises(ValueError):
                t.record_delivery("ana", start, end)
        assert t.total_cost() == 0

    def test_adding_a_driver_twice_keeps_the_first(self):
        t = fleet(ana=3600)
        with pytest.raises(ValueError):
            t.add_driver("ana", 7200)
        t.record_delivery("ana", 0, 10)
        assert t.total_cost() == 10
