"""The mazes in the mazes folder."""
from pathlib import Path

from mazekit.maze import load_maze
from mazekit.solver import solve

MAZES = Path(__file__).parent.parent / "mazes"


def moves(name):
    return len(solve(load_maze(MAZES / name))) - 1


def test_corner():
    assert moves("corner.txt") == 10


def test_gates():
    assert moves("gates.txt") == 14


def test_winding():
    assert moves("winding.txt") == 12
