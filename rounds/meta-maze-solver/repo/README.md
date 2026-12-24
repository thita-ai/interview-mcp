# mazekit

Finds the shortest way through a text maze and prints it.

    .venv/bin/python -m mazekit.main mazes/corner.txt

## Run the tests

    .venv/bin/python -m pytest

Each test has a time limit of 10 seconds.

This file is the contract. Where the code or a test disagrees with it, this file is right.

## Maze files

One line per row, all rows the same length. A maze does not need a wall around it.

| Symbol | Meaning |
|---|---|
| `#` | wall |
| `.` | floor |
| `S` | start (exactly one) |
| `E` | exit (exactly one) |
| `>` `<` `^` `v` | one-way gate |

Anything else, or rows of different lengths, is an error: `Maze.from_text` raises `ValueError`.

## Moving

- A move goes one cell up, down, left or right. You cannot leave the grid or enter a wall.
- You can step onto a gate only while moving the way it points (`>` right, `<` left, `^` up, `v` down), and you can only
  step off it by moving that same way.

## The code you can rely on

- `Maze.from_text(text)` and `load_maze(path)` in `mazekit/maze.py`.
- `solve(maze)` in `mazekit/solver.py` returns a shortest route as a list of `(row, column)` pairs, counted from 0, with
  every cell you stand on from `S` to `E`, both included. It returns `None` when there is no route. When several routes
  are equally short, any one of them will do. The number of moves is one less than the length of the list.
- `render(maze, path)` in `mazekit/render.py` returns the maze as text, rows joined by `\n` with no newline at the end.
  Floor cells on the route become `*`. Every other symbol stays as it is. The maze itself is not changed.
