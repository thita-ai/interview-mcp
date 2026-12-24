from cache import Cache


def make(capacity):
    now = [0]
    return Cache(capacity, clock=lambda: now[0]), now


class TestExpiry:
    def test_gone_exactly_when_the_time_is_up(self):
        c, now = make(2)
        now[0] = 10
        c.put("a", 1, ttl=5)
        now[0] = 14.5
        assert c.get("a") == 1
        now[0] = 15
        assert c.get("a") is None

    def test_no_ttl_never_expires(self):
        c, now = make(2)
        c.put("a", 1)
        now[0] = 10**9
        assert c.get("a") == 1

    def test_writing_again_sets_the_time_again(self):
        c, now = make(2)
        c.put("a", 1, ttl=5)
        now[0] = 4
        c.put("a", 2, ttl=5)
        now[0] = 8
        assert c.get("a") == 2
        now[0] = 9
        assert c.get("a") is None

    def test_writing_again_without_ttl_removes_the_limit(self):
        c, now = make(2)
        c.put("a", 1, ttl=5)
        c.put("a", 2)
        now[0] = 50
        assert c.get("a") == 2

    def test_writing_again_with_a_shorter_ttl(self):
        c, now = make(2)
        c.put("a", 1)
        c.put("a", 2, ttl=3)
        now[0] = 3
        assert c.get("a") is None

    def test_reading_does_not_extend_the_time(self):
        c, now = make(2)
        c.put("a", 1, ttl=5)
        now[0] = 4
        assert c.get("a") == 1
        now[0] = 5
        assert c.get("a") is None

    def test_an_expired_key_can_be_written_again(self):
        c, now = make(2)
        c.put("a", 1, ttl=5)
        now[0] = 9
        c.put("a", 2, ttl=5)
        assert c.get("a") == 2


class TestRoom:
    def test_a_newer_expired_entry_goes_before_an_older_live_one(self):
        c, now = make(2)
        c.put("live", 1, ttl=100)
        c.put("short", 2, ttl=5)
        now[0] = 6
        c.put("new", 3, ttl=100)
        assert c.get("live") == 1
        assert c.get("new") == 3

    def test_expired_in_the_middle(self):
        c, now = make(3)
        c.put("a", 1)
        c.put("b", 2, ttl=5)
        c.put("c", 3)
        now[0] = 5
        c.put("d", 4)
        assert [c.get(k) for k in "abcd"] == [1, None, 3, 4]

    def test_room_freed_by_several_expired_entries_is_all_usable(self):
        c, now = make(3)
        c.put("keep", 0)
        c.put("x", 1, ttl=5)
        c.put("y", 2, ttl=5)
        now[0] = 7
        c.put("p", 3)
        c.put("q", 4)
        assert [c.get(k) for k in ("keep", "p", "q")] == [0, 3, 4]

    def test_without_anything_expired_the_oldest_still_goes(self):
        c, now = make(2)
        c.put("a", 1, ttl=50)
        c.put("b", 2, ttl=5)
        now[0] = 4
        c.put("c", 3)
        assert [c.get(k) for k in "abc"] == [None, 2, 3]
