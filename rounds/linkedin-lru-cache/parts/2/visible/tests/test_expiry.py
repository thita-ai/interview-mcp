from cache import Cache


def test_an_entry_expires():
    now = [100]
    c = Cache(2, clock=lambda: now[0])
    c.put("a", 1, ttl=5)
    now[0] = 104
    assert c.get("a") == 1
    now[0] = 106
    assert c.get("a") is None
