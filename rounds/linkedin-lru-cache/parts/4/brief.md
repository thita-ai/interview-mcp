**Part 4 of 4: threads.** Several threads now share one cache and call `get`, `put` and `stats` at the same time.

Everything from parts 1 to 3 must still hold: nothing raises, there are never more than `capacity` entries, every `get` is counted once and every eviction and expiry is counted once.

Keys can be your user's own objects, and hashing one may take a while and let other threads run. Don't rely on any line of Python finishing before another thread starts.

Be ready to say what your approach costs when many threads are waiting, and what you would change for a service under heavy load.
