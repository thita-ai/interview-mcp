import sys

from .maze import load_maze
from .render import render
from .solver import solve


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: python -m mazekit.main <maze file>")
        return 2
    try:
        maze = load_maze(argv[0])
    except (OSError, ValueError) as problem:
        print(f"Could not read the maze: {problem}")
        return 2
    path = solve(maze)
    if path is None:
        print("No route.")
        return 1
    print(render(maze, path))
    print(f"{len(path) - 1} moves")
    return 0


if __name__ == "__main__":
    sys.exit(main())
