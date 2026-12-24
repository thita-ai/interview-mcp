New rule: keys and doors.

- `a` `b` `c` `d` are keys and `A` `B` `C` `D` are doors. They are now valid maze symbols.
- Stepping onto a key picks it up. You keep it, and it opens every door with the same letter.
- A door is a wall until you hold its key.
- Keys and doors stay on the printed maze.

`solve` still returns a shortest route from `S` to `E` with every cell you stand on. A route may now pass through a cell more than once.
