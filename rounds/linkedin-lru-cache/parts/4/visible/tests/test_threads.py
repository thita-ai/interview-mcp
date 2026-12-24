import threading

from cache import Cache


def test_two_threads_can_share_it():
    c = Cache(100)

    def write(name):
        for i in range(40):
            c.put((name, i), i)
            assert c.get((name, i)) == i

    threads = [threading.Thread(target=write, args=(name,)) for name in "ab"]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert c.stats()["hits"] == 80
