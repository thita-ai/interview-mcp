import time

from cache import Cache


class TestOrder:
    def test_rewriting_a_key_counts_as_use(self):
        c = Cache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("a", 9)
        c.put("c", 3)
        assert c.get("a") == 9
        assert c.get("b") is None

    def test_rewriting_drops_nothing(self):
        c = Cache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("b", 3)
        assert c.get("a") == 1
        assert c.get("b") == 3

    def test_a_miss_changes_nothing(self):
        c = Cache(2)
        c.put("a", 1)
        c.put("b", 2)
        assert c.get("x") is None
        c.put("c", 3)
        assert c.get("a") is None
        assert c.get("b") == 2

    def test_falsy_values_count_as_values_and_as_use(self):
        c = Cache(2)
        c.put("a", 0)
        c.put("b", "")
        assert c.get("a") == 0
        c.put("c", [])
        assert c.get("b") is None
        assert c.get("a") == 0
        assert c.get("c") == []

    def test_room_for_one(self):
        c = Cache(1)
        c.put("a", 1)
        c.put("a", 2)
        assert c.get("a") == 2
        c.put("b", 3)
        assert c.get("a") is None
        assert c.get("b") == 3


class Key:
    """An ordinary key of your own class. Comparing two of them takes much longer than looking one up in a dict."""

    def __init__(self, number):
        self.number = number

    def __eq__(self, other):
        return isinstance(other, Key) and self.number == other.number

    def __hash__(self):
        return hash(self.number)


class TestSpeed:
    def test_reads_and_rewrites_do_not_slow_down_with_size(self):
        size = 20_000
        keys = [Key(i) for i in range(size)]
        c = Cache(size)
        start = time.process_time()

        def still_in_time():
            # Processor time, so a busy machine doesn't count. Constant-time code needs well under a second here.
            assert time.process_time() - start < 8, "too slow for a cache of this size"

        for i, key in enumerate(keys):
            c.put(key, i)
            if i % 100 == 0:
                still_in_time()
        for turn in range(size):
            i = turn * 7919 % size
            assert c.get(keys[i]) == i
            c.put(keys[(i + size // 2) % size], (i + size // 2) % size)
            if turn % 50 == 0:
                still_in_time()
