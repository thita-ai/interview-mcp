from cache import Cache


def make(capacity):
    now = [0]
    return Cache(capacity, clock=lambda: now[0]), now


def counts(c):
    s = c.stats()
    return s["hits"], s["misses"], s["evictions"], s["expired"]


class TestCounts:
    def test_starts_at_zero(self):
        c, _ = make(2)
        assert counts(c) == (0, 0, 0, 0)

    def test_reading_an_expired_entry_is_a_miss_and_counted_once(self):
        c, now = make(2)
        c.put("a", 1, ttl=5)
        now[0] = 5
        c.get("a")
        c.get("a")
        assert counts(c) == (0, 2, 0, 1)
        assert counts(c) == (0, 2, 0, 1)

    def test_entries_nobody_touched_are_counted_when_you_ask(self):
        c, now = make(5)
        c.put("a", 1, ttl=5)
        c.put("b", 2, ttl=5)
        c.put("c", 3, ttl=50)
        now[0] = 6
        assert counts(c) == (0, 0, 0, 2)
        now[0] = 60
        assert counts(c) == (0, 0, 0, 3)

    def test_making_room_with_an_expired_entry_is_not_an_eviction(self):
        c, now = make(2)
        c.put("live", 1, ttl=100)
        c.put("short", 2, ttl=5)
        now[0] = 6
        c.put("new", 3)
        assert counts(c) == (0, 0, 0, 1)

    def test_an_expired_oldest_entry_is_not_an_eviction_either(self):
        c, now = make(1)
        c.put("a", 1, ttl=5)
        now[0] = 6
        c.put("b", 2)
        assert counts(c) == (0, 0, 0, 1)

    def test_writing_over_a_live_key_counts_nothing(self):
        c, now = make(1)
        c.put("a", 1, ttl=5)
        now[0] = 4
        c.put("a", 2, ttl=5)
        now[0] = 8
        assert counts(c) == (0, 0, 0, 0)

    def test_writing_over_an_expired_key_counts_the_old_entry(self):
        c, now = make(2)
        c.put("a", 1, ttl=5)
        now[0] = 6
        c.put("a", 2, ttl=5)
        assert counts(c) == (0, 0, 0, 1)
        now[0] = 20
        assert counts(c) == (0, 0, 0, 2)

    def test_an_evicted_entry_is_not_counted_as_expired_later(self):
        c, now = make(1)
        c.put("a", 1, ttl=5)
        c.put("b", 2)
        now[0] = 100
        assert counts(c) == (0, 0, 1, 0)

    def test_the_dict_is_a_copy(self):
        c, _ = make(2)
        first = c.stats()
        c.get("nope")
        assert first["misses"] == 0
        second = c.stats()
        second["misses"] = 99
        assert c.stats()["misses"] == 1
