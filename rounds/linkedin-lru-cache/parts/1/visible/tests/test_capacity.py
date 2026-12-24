from cache import Cache


def test_stores_and_reads():
    c = Cache(2)
    c.put("a", 1)
    assert c.get("a") == 1
    assert c.get("zz") is None


def test_drops_the_least_recently_used():
    c = Cache(2)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    c.put("c", 3)
    assert c.get("b") is None
    assert c.get("a") == 1
    assert c.get("c") == 3
