import pytest

from tracker import DeliveryTracker


def one(rate=3600):
    t = DeliveryTracker()
    t.add_driver("ana", rate)
    return t


class TestRates:
    def test_the_new_rate_starts_on_that_second(self):
        t = one()
        t.change_rate("ana", 7200, 100)
        assert [t.rate_at("ana", s) for s in (0, 99, 100, 101)] == [3600, 3600, 7200, 7200]
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ana", 100, 101)
        assert t.total_cost() == 102

    def test_a_change_reaches_deliveries_already_recorded(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        assert t.total_cost() == 100
        t.change_rate("ana", 7200, 60)
        assert t.total_cost() == 140
        assert t.unpaid_cost() == 140
        assert t.pay_up_to(100) == 140

    def test_changes_arriving_out_of_order(self):
        t = one()
        t.change_rate("ana", 36000, 200)
        t.change_rate("ana", 7200, 100)
        assert [t.rate_at("ana", s) for s in (50, 150, 250)] == [3600, 7200, 36000]
        t.record_delivery("ana", 50, 250)
        assert t.total_cost() == 50 + 200 + 500

    def test_the_same_date_replaces(self):
        t = one()
        t.change_rate("ana", 7200, 100)
        t.change_rate("ana", 10800, 100)
        assert t.rate_at("ana", 100) == 10800
        t.record_delivery("ana", 90, 110)
        assert t.total_cost() == 40

    def test_one_drivers_change_leaves_the_others(self):
        t = one()
        t.add_driver("ben", 3600)
        t.record_delivery("ben", 0, 100)
        t.change_rate("ana", 7200, 0)
        assert t.rate_at("ben", 50) == 3600
        assert t.total_cost() == 100

    def test_rounded_once_across_a_change(self):
        t = one(1440)
        t.change_rate("ana", 1441, 1)
        t.record_delivery("ana", 0, 2)
        assert t.total_cost() == 1

    def test_unknown_driver(self):
        t = one()
        with pytest.raises(ValueError):
            t.change_rate("zed", 100, 0)
        with pytest.raises(ValueError):
            t.rate_at("zed", 0)


class TestPaidStaysPaid:
    def test_a_backdated_change_leaves_paid_work_alone(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ana", 0, 300)
        assert t.pay_up_to(100) == 100
        t.change_rate("ana", 7200, 0)
        assert t.unpaid_cost() == 600
        assert t.total_cost() == 700
        assert t.pay_up_to(100) == 0
        assert t.pay_up_to(300) == 600
        assert t.total_cost() == 700

    def test_work_recorded_after_a_payment_uses_the_rate_of_its_own_time(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        t.pay_up_to(100)
        t.change_rate("ana", 7200, 50)
        t.record_delivery("ana", 0, 100)
        assert t.unpaid_cost() == 150
        assert t.total_cost() == 250
