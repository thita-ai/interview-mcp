from pathlib import Path

from tests.base import COLUMNS, exports, impact

DATA = Path(__file__).parent.parent / "data"
LAST_WEEK = {
    "c-005": 1, "c-008": 2, "c-011": 1, "c-014": 2, "c-015": 1, "c-018": 2, "c-021": 1, "c-027": 1,
    "c-028": 2, "c-031": 2, "c-034": 2, "c-037": 2, "c-040": 1, "c-041": 4, "c-043": 1, "c-046": 4,
    "c-049": 2, "c-050": 1, "c-053": 1, "c-056": 2, "c-057": 1, "c-058": 4,
}


class TestWhoWasAffected:
    def test_a_message_that_never_arrived_is_not_an_extra(self, tmp_path):
        queue, report = exports(tmp_path, [("m-1", "t-1")], [])
        report.write_text(COLUMNS
                          + "2026-09-01T10:00:00Z,not_delivered,sms,c-1,large_amount,al-1,m-1\n"
                          + "2026-09-01T10:01:00Z,delivered,sms,c-1,large_amount,al-1,m-1\n", encoding="utf-8")
        assert impact(queue, report) == {"customers": {}, "extra_messages": 0}

    def test_identical_payments_are_not_repeats(self, tmp_path):
        queue, report = exports(tmp_path, [("m-1", "t-1"), ("m-2", "t-2")],
                                [("sms", "c-1", "al-1", "m-1"), ("sms", "c-1", "al-2", "m-2")])
        assert impact(queue, report) == {"customers": {}, "extra_messages": 0}

    def test_two_rules_on_one_payment_are_not_repeats(self, tmp_path):
        queue, report = exports(tmp_path, [("m-1", "t-1")], [])
        report.write_text(COLUMNS
                          + "2026-09-01T10:00:00Z,delivered,sms,c-1,large_amount,al-1,m-1\n"
                          + "2026-09-01T10:00:00Z,delivered,sms,c-1,abroad,al-2,m-1\n", encoding="utf-8")
        assert impact(queue, report) == {"customers": {}, "extra_messages": 0}


class TestLastWeek:
    def test_the_customers_and_their_counts(self):
        got = impact(DATA / "deliveries.jsonl", DATA / "provider_report.csv")
        assert got["customers"] == LAST_WEEK

    def test_the_total(self):
        got = impact(DATA / "deliveries.jsonl", DATA / "provider_report.csv")
        assert got["extra_messages"] == sum(LAST_WEEK.values())
