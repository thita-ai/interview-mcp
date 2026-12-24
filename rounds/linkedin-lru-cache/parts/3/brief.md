**Part 3 of 4: metrics.** Add `stats()`. It returns a new dict with the counts so far, under the keys `hits`, `misses`, `evictions` and `expired`. Changing that dict does not change the cache.

- `hits` and `misses`: every `get` adds exactly one to one of them. It is a miss if the key was never there, was dropped, or has expired. `put` and `stats` add to neither.
- `evictions`: live entries dropped to make room.
- `expired`: entries whose time ran out while they were in the cache. Each counts once. `stats()` includes every entry whose time is up at the moment you call it, whether or not anything has touched it since.
- An entry that has expired is never also an eviction, even if it is removed to make room.
- `put` on a live key is neither an eviction nor an expiry. `put` on a key whose entry has expired counts that old entry once under `expired`, then stores the new one.
