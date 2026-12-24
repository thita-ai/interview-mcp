import time

from tracker import DeliveryTracker


class TestSpeed:
    def test_totals_and_recording_stay_quick_as_deliveries_pile_up(self):
        t = DeliveryTracker()
        for name in "abcd":
            t.add_driver(name, 3600)
        start = time.process_time()
        total = 0
        for i in range(100_000):
            t.record_delivery("abcd"[i % 4], i, i + 10)
            total += 10
            assert t.total_cost() == total
            assert t.unpaid_cost() == total
            if i % 100 == 0:
                # Processor time, so a busy machine doesn't count. Constant-time totals need a second or two here.
                assert time.process_time() - start < 20, f"too slow: only {i} deliveries in 20 seconds of processor time"


class TestFastTotalsStayRight:
    def test_a_long_mix_of_calls(self):
        t = DeliveryTracker()
        t.add_driver("ana", 3600)
        t.add_driver("ben", 1001)
        t.record_delivery("ana", 0, 100)
        t.record_delivery("ben", 0, 1800)
        assert t.total_cost() == 601
        assert t.pay_up_to(100) == 100
        t.change_rate("ben", 2002, 900)
        assert (t.total_cost(), t.unpaid_cost()) == (100 + 751, 751)
        t.change_rate("ana", 7200, 0)
        assert (t.total_cost(), t.unpaid_cost()) == (851, 751)
        t.record_delivery("ana", 10, 20)
        assert (t.total_cost(), t.unpaid_cost()) == (871, 771)
        assert t.pay_up_to(5000) == 771
        t.change_rate("ben", 9999, 0)
        assert (t.total_cost(), t.unpaid_cost()) == (871, 0)
        t.record_delivery("ben", 0, 3600)
        assert t.unpaid_cost() == (900 * 9999 + 2700 * 2002 + 1800) // 3600
