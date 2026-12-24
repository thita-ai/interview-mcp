"""Drawing a route on top of a maze."""

from .maze import FLOOR

MARK = "*"


def render(maze, path):
    canvas = [list(row) for row in maze.grid]
    for row, column in path or []:
        if canvas[row][column] == FLOOR:
            canvas[row][column] = MARK
    return "\n".join("".join(row) for row in canvas)
