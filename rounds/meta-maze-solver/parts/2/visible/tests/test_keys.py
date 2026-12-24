from mazekit.maze import Maze
from mazekit.solver import solve


class TestKeys:
    def test_a_door_needs_its_key(self):
        assert solve(Maze.from_text("S.A.E")) is None

    def test_go_back_for_the_key(self):
        path = solve(Maze.from_text("a.S.A.E"))
        assert path is not None and len(path) - 1 == 8
