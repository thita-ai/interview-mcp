from cache import Cache


def test_counts_hits_misses_and_evictions():
    c = Cache(1)
    c.put("a", 1)
    c.get("a")
    c.get("nope")
    c.put("b", 2)
    assert c.stats() == {"hits": 1, "misses": 1, "evictions": 1, "expired": 0}
