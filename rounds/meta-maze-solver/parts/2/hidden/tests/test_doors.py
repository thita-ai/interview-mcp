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
        assert abs(to_r - r) + abs(to_c - c) == 1
        assert 0 <= to_r < len(rows) and 0 <= to_c < len(rows[0])
        symbol = rows[to_r][to_c]
        assert symbol != "#" and (symbol not in "ABCD" or symbol.lower() in held)
        if symbol in "abcd":
            held.add(symbol)
    assert len(path) - 1 == moves


class TestKeys:
    def test_one_key_opens_two_doors(self):
        shortest("SaA.A.E", 6)

    def test_the_wrong_key_does_not_help(self):
        assert solve(Maze.from_text("Sb.A.E")) is None

    def test_a_key_behind_another_door(self):
        shortest("bA.a.S.B.E", 14)

    def test_a_key_on_one_branch_is_not_held_on_another(self):
        shortest("a....\n.###.\nS.#..\n.##..\n..AE.", 9)

    def test_skips_a_key_it_does_not_need(self):
        shortest("a.S...E", 4)

    def test_no_route_when_the_key_is_behind_its_own_door(self):
        assert solve(Maze.from_text("S.AaE\n.....\n####.")) is not None
        assert solve(Maze.from_text("S.A.a\n..#..\n###E.")) is None

    def test_all_four(self):
        shortest("SaAbBcCdDE", 9)

    def test_keys_and_doors_stay_on_the_picture(self):
        maze = Maze.from_text("SaA.E")
        assert render(maze, solve(maze)) == "SaA*E"

    def test_other_letters_are_still_refused(self):
        with pytest.raises(ValueError):
            Maze.from_text("SzE")
