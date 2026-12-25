from tests.base import exports, impact


def test_counts_the_messages_too_many(tmp_path):
    queue, report = exports(tmp_path, [("m-1", "t-1"), ("m-2", "t-1"), ("m-3", "t-2"), ("m-4", "t-3")], [
        ("sms", "c-1", "al-1", "m-1"),
        ("sms", "c-1", "al-2", "m-2"),
        ("sms", "c-2", "al-3", "m-3"),
        ("sms", "c-2", "al-3", "m-3"),
        ("sms", "c-2", "al-3", "m-3"),
        ("sms", "c-3", "al-4", "m-4"),
        ("email", "c-3", "al-4", "m-4"),
    ])
    assert impact(queue, report) == {"customers": {"c-1": 1, "c-2": 2}, "extra_messages": 3}


def test_nobody_got_repeats(tmp_path):
    queue, report = exports(tmp_path, [("m-1", "t-1")], [("sms", "c-1", "al-1", "m-1")])
    assert impact(queue, report) == {"customers": {}, "extra_messages": 0}
