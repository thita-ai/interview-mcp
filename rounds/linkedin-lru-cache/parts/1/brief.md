**Part 1 of 4: capacity.** Finish `get` and `put` in `cache.py`. Leave `ttl` alone for now.

- `put(key, value)` stores the value. If the key is already there, its value is replaced and nothing is dropped.
- `get(key)` returns the value, or `None` if the key isn't there.
- The cache never holds more than `capacity` entries. When a new key arrives and the cache is full, the least recently used entry is dropped.
- "Used" means read by a `get` that found it, or written by `put` (new key or existing one).
- `get`, and `put` of a key that is already there, must not get noticeably slower as the cache grows (constant or logarithmic time).

Before you write code, tell your assistant which data structure you will use and why. In the real round you have to explain your approach.
