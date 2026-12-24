from mazekit.maze import Maze
from mazekit.render import render
from mazekit.solver import solve

GATE = {">": (0, 1), "<": (0, -1), "^": (-1, 0), "v": (1, 0)}


def shortest(text, moves):
    """The route is checked against the README's rules, so any shortest one passes."""
    rows = text.split("\n")
    path = solve(Maze.from_text(text))
    assert path is not None, "there is a route"
    path = [tuple(cell) for cell in path]
    assert rows[path[0][0]][path[0][1]] == "S" and rows[path[-1][0]][path[-1][1]] == "E"
    for (r, c), (to_r, to_c) in zip(path, path[1:]):
        step = (to_r - r, to_c - c)
        assert abs(step[0]) + abs(step[1]) == 1
        assert 0 <= to_r < len(rows) and 0 <= to_c < len(rows[0]) and rows[to_r][to_c] != "#"
        for symbol in (rows[r][c], rows[to_r][to_c]):
            assert symbol not in GATE or GATE[symbol] == step
    assert len(path) - 1 == moves


ROOM = "\n".join(["S" + "." * 11] + ["." * 12] * 10 + ["." * 11 + "E"])


class TestSearch:
    def test_large_open_room(self):
        shortest(ROOM, 22)

    def test_open_room_with_the_exit_walled_in(self):
        rows = ROOM.split("\n")
        rows[-2] = "." * 10 + "##"
        rows[-1] = "." * 10 + "#E"
        assert solve(Maze.from_text("\n".join(rows))) is None

    def test_rooms_joined_by_a_doorway(self):
        shortest("S....#.....\n.....#.....\n...........\n.....#.....\n.....#....E", 14)


class TestEdges:
    def test_no_way_round_the_bottom(self):
        assert solve(Maze.from_text("...\n###\nS#E")) is None

    def test_no_way_round_the_left(self):
        assert solve(Maze.from_text("S#.\n.#.\n##.\n.#E")) is None

    def test_route_along_the_edge(self):
        shortest("S#E\n.#.\n...", 6)


class TestPrinting:
    def test_gates_stay_on_the_picture(self):
        maze = Maze.from_text("S>.\n##v\nE<.")
        picture = render(maze, solve(maze))
        assert picture == "S>*\n##v\nE<*"

    def test_the_maze_is_not_changed(self):
        maze = Maze.from_text("S..E")
        render(maze, solve(maze))
        assert render(maze, None) == "S..E"


class TestGates:
    def test_cannot_walk_a_gate_backwards(self):
        assert solve(Maze.from_text("S.<.E")) is None

    def test_cannot_turn_off_part_way(self):
        shortest("S>.\n#E.", 4)

    def test_goes_the_long_way_round(self):
        shortest("S.<.E\n.....", 6)
