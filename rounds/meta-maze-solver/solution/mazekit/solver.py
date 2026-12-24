"""Breadth first search over where you are and which keys you hold."""
from collections import deque

from .maze import DOORS, EXIT, KEYS, START
from .moves import neighbours


def solve(maze):
    start, goal = (maze.find(START), frozenset()), maze.find(EXIT)
    before = {start: None}
    queue = deque([start])

    while queue:
        state = queue.popleft()
        cell, held = state
        if cell == goal:
            path = []
            while state:
                path.append(state[0])
                state = before[state]
            return path[::-1]
        for target in neighbours(maze, cell):
            symbol = maze.at(target)
            if symbol in DOORS and symbol.lower() not in held:
                continue
            after = (target, held | {symbol} if symbol in KEYS else held)
            if after not in before:
                before[after] = state
                queue.append(after)

    return None
