"""Reading a maze and asking questions about its cells."""

WALL = "#"
FLOOR = "."
START = "S"
EXIT = "E"
GATES = {">": (0, 1), "<": (0, -1), "^": (-1, 0), "v": (1, 0)}

SYMBOLS = {WALL, FLOOR, START, EXIT, *GATES}


class Maze:
    def __init__(self, rows):
        self.grid = list(rows)
        self.height = len(self.grid)
        self.width = len(self.grid[0])

    @classmethod
    def from_text(cls, text):
        rows = text.strip("\n").splitlines()
        if not rows or not rows[0]:
            raise ValueError("the maze is empty")
        if any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("rows have different lengths")
        unknown = set("".join(rows)) - SYMBOLS
        if unknown:
            raise ValueError(f"unknown symbols: {''.join(sorted(unknown))}")
        for needed in (START, EXIT):
            if sum(row.count(needed) for row in rows) != 1:
                raise ValueError(f"the maze needs exactly one {needed}")
        return cls(rows)

    def in_bounds(self, cell):
        row, column = cell
        return 0 <= row < self.height and 0 <= column < self.width

    def at(self, cell):
        row, column = cell
        return self.grid[row][column]

    def find(self, symbol):
        """The first cell holding this symbol, reading row by row."""
        for row, line in enumerate(self.grid):
            for column, found in enumerate(line):
                if found == symbol:
                    return (row, column)
        return None


def load_maze(path):
    with open(path, encoding="utf-8") as f:
        return Maze.from_text(f.read())
