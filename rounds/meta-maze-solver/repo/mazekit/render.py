"""Drawing a route on top of a maze."""

MARK = "*"


def render(maze, path):
    canvas = [list(row) for row in maze.grid]
    for row, column in path or []:
        canvas[row][column] = MARK
    return "\n".join("".join(row) for row in canvas)
