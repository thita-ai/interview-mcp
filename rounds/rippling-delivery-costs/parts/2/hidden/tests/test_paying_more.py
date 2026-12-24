from tracker import DeliveryTracker


def one():
    t = DeliveryTracker()
    t.add_driver("ana", 3600)
    return t


class TestPaying:
    def test_ending_exactly_at_the_time_is_paid(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        assert t.pay_up_to(99) == 0
        assert t.pay_up_to(100) == 100

    def test_a_delivery_still_running_is_not_paid_in_part(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        assert t.pay_up_to(50) == 0
        assert t.unpaid_cost() == 100

    def test_recorded_out_of_order(self):
        t = one()
        t.record_delivery("ana", 500, 900)
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ana", 0, 700)
        assert t.pay_up_to(700) == 800
        assert t.unpaid_cost() == 400

    def test_recorded_after_a_payment(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        assert t.pay_up_to(1000) == 100
        t.record_delivery("ana", 0, 40)
        assert t.unpaid_cost() == 40
        assert t.pay_up_to(500) == 40
        assert t.pay_up_to(1000) == 0
        assert t.total_cost() == 140

    def test_an_earlier_time_later_on(self):
        t = one()
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ana", 0, 300)
        assert t.pay_up_to(200) == 100
        assert t.pay_up_to(100) == 0
        assert t.pay_up_to(300) == 300

    def test_paid_amounts_are_rounded_per_delivery(self):
        t = DeliveryTracker()
        t.add_driver("ana", 1001)
        t.record_delivery("ana", 0, 1800)
        t.record_delivery("ana", 0, 1800)
        assert t.pay_up_to(1800) == 1002
