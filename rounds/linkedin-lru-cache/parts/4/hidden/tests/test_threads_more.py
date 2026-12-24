import threading
import time

from cache import Cache

THREADS = 8


class Key:
    """A key whose hash takes a moment, so other threads get to run in the middle of a cache call."""

    def __init__(self, name):
        self.name = name

    def __hash__(self):
        time.sleep(0.0002)
        return hash(self.name)

    def __repr__(self):
        return f"Key({self.name!r})"


def together(work):
    """Run work(n) in several threads that start at the same moment. Returns what went wrong."""
    gate, problems = threading.Barrier(THREADS), []

    def body(n):
        try:
            gate.wait(10)
            work(n)
        except BaseException as e:
            problems.append(repr(e))

    threads = [threading.Thread(target=body, args=(n,), daemon=True) for n in range(THREADS)]
    for t in threads:
        t.start()
    until = time.monotonic() + 15
    for t in threads:
        t.join(max(0, until - time.monotonic()))
    if any(t.is_alive() for t in threads):
        problems.append("some threads never finished")
    return problems


class TestSharing:
    def test_many_readers_of_one_entry_all_get_it(self):
        c = Cache(4, clock=lambda: 0)
        key, seen = Key("a"), []
        c.put(key, 1)
        problems = together(lambda n: seen.extend(c.get(key) for _ in range(6)))
        assert not problems
        assert seen == [1] * (THREADS * 6)
        assert c.stats()["hits"] == THREADS * 6

    def test_one_expired_entry_read_by_many_is_counted_once(self):
        now = [0]
        c = Cache(4, clock=lambda: now[0])
        for round_no in range(1, 7):
            key, seen = Key(round_no), []
            c.put(key, 1, ttl=5)
            now[0] += 10
            problems = together(lambda n: seen.append(c.get(key)))
            assert not problems
            assert seen == [None] * THREADS
            s = c.stats()
            assert (s["misses"], s["expired"]) == (THREADS * round_no, round_no)

    def test_writers_filling_a_full_cache(self):
        c = Cache(4, clock=lambda: 0)
        keys = [[Key((n, i)) for i in range(15)] for n in range(THREADS)]

        def write(n):
            for key in keys[n]:
                c.put(key, 1)

        assert not together(write)
        total = THREADS * 15
        assert c.stats()["evictions"] == total - 4
        assert sum(c.get(key) is not None for group in keys for key in group) == 4

    def test_reading_while_others_push_entries_out(self):
        c = Cache(3, clock=lambda: 0)
        shared = [Key(i) for i in range(5)]
        gets = []

        def work(n):
            for i in range(30):
                key = shared[(n + i) % len(shared)]
                if (n + i // 3) % 2:
                    c.put(key, 1)
                else:
                    assert c.get(key) in (None, 1)
                    gets.append(1)
                if i % 10 == 9:
                    c.stats()

        assert not together(work)
        s = c.stats()
        assert s["hits"] + s["misses"] == len(gets)
        assert sum(c.get(key) is not None for key in shared) == 3

    def test_expiry_while_many_threads_write_and_read(self):
        now = [0]
        c = Cache(3, clock=lambda: now[0])
        old = [Key(("old", i)) for i in range(3)]
        for key in old:
            c.put(key, 1, ttl=5)
        now[0] = 10
        new = [Key(("new", n)) for n in range(THREADS)]

        def work(n):
            assert c.get(old[n % 3]) is None
            c.put(new[n], 1)
            c.stats()

        assert not together(work)
        s = c.stats()
        assert (s["misses"], s["expired"], s["evictions"]) == (THREADS, 3, THREADS - 3)
        assert sum(c.get(key) is not None for key in new) == 3
