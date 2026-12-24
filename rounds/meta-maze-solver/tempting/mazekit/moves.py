"""Which cells can be reached from a cell in one move."""
from .maze import GATES, WALL

STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def allowed(maze, cell, target, step):
    if not maze.in_bounds(target) or maze.at(target) == WALL:
        return False
    leaving = GATES.get(maze.at(cell))
    if leaving and leaving != step:
        return False
    entering = GATES.get(maze.at(target))
    return not entering or entering == step


def neighbours(maze, cell):
    row, column = cell
    for step in STEPS:
        target = (row + step[0], column + step[1])
        if allowed(maze, cell, target, step):
            yield target
    if cell in maze.twins:
        yield maze.twins[cell]
