"""Reading a maze and asking questions about its cells."""

WALL = "#"
FLOOR = "."
START = "S"
EXIT = "E"
GATES = {">": (0, 1), "<": (0, -1), "^": (-1, 0), "v": (1, 0)}
KEYS = "abcd"
DOORS = "ABCD"
PORTALS = "123456789"

SYMBOLS = {WALL, FLOOR, START, EXIT, *GATES, *KEYS, *DOORS, *PORTALS}


class Maze:
    def __init__(self, rows):
        self.grid = list(rows)
        self.height = len(self.grid)
        self.width = len(self.grid[0])
        self.places = {}
        for row, line in enumerate(self.grid):
            for column, found in enumerate(line):
                if found in (START, EXIT) or found in PORTALS:
                    self.places.setdefault(found, []).append((row, column))
        self.twins = {}
        for symbol, cells in self.places.items():
            if symbol in PORTALS:
                if len(cells) != 2:
                    raise ValueError(f"portal {symbol} must appear exactly twice")
                self.twins[cells[0]], self.twins[cells[1]] = cells[1], cells[0]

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
        cells = self.places.get(symbol)
        return cells[0] if cells else None


def load_maze(path):
    with open(path, encoding="utf-8") as f:
        return Maze.from_text(f.read())
