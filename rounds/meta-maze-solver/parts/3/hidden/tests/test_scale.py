import pytest

from mazekit.maze import Maze
from mazekit.render import render
from mazekit.solver import solve


def shortest(text, moves):
    """Checks the route against the rules, so any shortest one passes."""
    rows = text.split("\n")
    path = solve(Maze.from_text(text))
    assert path is not None, "there is a route"
    path = [tuple(cell) for cell in path]
    assert rows[path[0][0]][path[0][1]] == "S" and rows[path[-1][0]][path[-1][1]] == "E"
    held = set()
    for (r, c), (to_r, to_c) in zip(path, path[1:]):
        assert 0 <= to_r < len(rows) and 0 <= to_c < len(rows[0])
        symbol = rows[to_r][to_c]
        jump = rows[r][c] in "123456789" and symbol == rows[r][c] and (r, c) != (to_r, to_c)
        assert jump or abs(to_r - r) + abs(to_c - c) == 1
        assert symbol != "#" and (symbol not in "ABCD" or symbol.lower() in held)
        if symbol in "abcd":
            held.add(symbol)
    assert len(path) - 1 == moves


def pillars(size=300):
    """A big floor with a pillar at every other cell, as a list of lists to draw on."""
    return [list("." * size) if r % 2 == 0 else list(".#" * (size // 2)) for r in range(size)]


def text(rows):
    return "\n".join("".join(row) for row in rows)


class TestPortals:
    def test_walking_past_is_better(self):
        shortest("S.1..E\n1#####", 5)

    def test_two_pairs_in_a_row(self):
        shortest("S1#12#2E", 5)

    def test_a_portal_behind_a_door(self):
        shortest("aSA1###1E", 6)

    def test_a_digit_three_times_is_an_error(self):
        with pytest.raises(ValueError):
            Maze.from_text("S111E")

    def test_portals_stay_on_the_picture(self):
        maze = Maze.from_text("S1##1.E")
        assert render(maze, solve(maze)) == "S1##1*E"

    def test_no_route(self):
        assert solve(Maze.from_text("S1#E\n1.#.")) is None


class TestLarge:
    def test_far_apart_portals(self):
        rows = pillars()
        rows[0][0], rows[299][298] = "S", "E"
        rows[0][2] = rows[298][298] = "1"
        shortest(text(rows), 4)

    def test_key_in_one_corner_door_by_the_exit(self):
        rows = pillars(200)
        rows[0][0], rows[199][198] = "S", "E"
        rows[0][198] = "a"
        rows[199][197] = rows[199][199] = rows[198][198] = "A"
        shortest(text(rows), 397)

    def test_no_way_out(self):
        rows = pillars()
        rows[0][0], rows[299][298] = "S", "E"
        rows[299][297] = rows[299][299] = rows[298][298] = "#"
        assert solve(Maze.from_text(text(rows))) is None
