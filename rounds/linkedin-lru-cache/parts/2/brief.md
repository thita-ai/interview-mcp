**Part 2 of 4: expiry.** `put(key, value, ttl=seconds)` gives an entry a limited life.

- `ttl` is a number above 0, or `None` for an entry that never expires.
- An entry written at time `t` can be read while `self.clock() < t + ttl`. From `t + ttl` on it has expired, and the cache behaves as if it isn't there.
- Every `put` sets the life again from scratch: the new `ttl` replaces the old one, including `None`. A `get` does not extend it.
- An expired entry never costs a live one its place. When room is needed and any entry has expired, no live entry is dropped.
- `get`, and `put` of a key that is already there, must still not get slower as the cache grows. Making room for a new key may look through the entries. Be ready to say how you would make that faster.
