import pytest

from mazekit.maze import Maze
from mazekit.solver import solve


class TestPortals:
    def test_a_portal_is_a_shortcut(self):
        assert solve(Maze.from_text("S1####1E")) == [(0, 0), (0, 1), (0, 6), (0, 7)]

    def test_a_single_digit_is_an_error(self):
        with pytest.raises(ValueError):
            Maze.from_text("S.1.E")


class TestLarge:
    def test_large_maze(self):
        """300 by 300 with a pillar at every other cell."""
        rows = [list("." * 300) if r % 2 == 0 else list(".#" * 150) for r in range(300)]
        rows[0][0], rows[299][298] = "S", "E"
        path = solve(Maze.from_text("\n".join("".join(row) for row in rows)))
        assert path is not None and len(path) - 1 == 597
