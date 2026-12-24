# 1. Run cases in parallel

A full run takes too long because cases go one at a time. This runs them on a thread pool, 4 by default, with
`--workers` to change it. Budget and results work as before.

Tried it on a 20 case set: all pass.
