from mazekit.maze import Maze
from mazekit.render import render
from mazekit.solver import solve


class TestSearch:
    def test_corridor(self):
        assert solve(Maze.from_text("S...E")) == [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)]

    def test_open_room_has_a_route(self):
        path = solve(Maze.from_text("S.....\n......\n......\n......\n......\n.....E"))
        assert path is not None and len(path) == 11

    def test_walled_off_exit(self):
        assert solve(Maze.from_text("S.#E")) is None


class TestGates:
    def test_cannot_turn_on_a_gate(self):
        assert solve(Maze.from_text("S>#\n#E#")) is None


class TestPrinting:
    def test_start_and_exit_keep_their_letters(self):
        maze = Maze.from_text("#####\n#S.E#\n#####")
        assert render(maze, [(1, 1), (1, 2), (1, 3)]) == "#####\n#S*E#\n#####"
