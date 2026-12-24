# Cache

One class, `Cache`, in `cache.py`. You build it in four parts. Each part adds rules, and the rules of earlier parts keep holding.

- `capacity` is a whole number, 1 or more.
- Keys are anything hashable. Values are anything except `None`, so `None` from `get` always means "not there". Values such as `0`, `""` and `[]` are ordinary values.
- Time comes only from `self.clock()`, which returns seconds and never goes backwards. Tests pass their own clock.
- Use the standard library. Extra methods and classes are fine.

The part you are on was given to you in the chat. Ask to see it again if you need to.

Run the tests with `.venv/bin/python -m pytest`.
