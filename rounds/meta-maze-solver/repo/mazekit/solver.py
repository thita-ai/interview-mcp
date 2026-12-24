"""Breadth first search from the start to the exit."""
from collections import deque

from .maze import EXIT, START
from .moves import neighbours

# Stops the search from running for ever on mazes with loops.
STEPS_PER_CELL = 4


def is_goal(maze, cell):
    return cell == maze.find(EXIT)


def solve(maze):
    queue = deque([[maze.find(START)]])
    budget = maze.height * maze.width * STEPS_PER_CELL

    while queue and budget:
        budget -= 1
        path = queue.popleft()
        cell = path[-1]
        if is_goal(maze, cell):
            return path
        for target in neighbours(maze, cell):
            if len(path) > 1 and target == path[-2]:
                continue
            queue.append(path + [target])

    return None
