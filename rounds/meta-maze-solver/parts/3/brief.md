Two more things.

**Portals.** The digits `1` to `9` are now valid maze symbols. A digit that is used must appear exactly twice, otherwise `Maze.from_text` raises `ValueError`. When you stand on a portal you may jump to its twin. The jump is one move, so the two cells appear next to each other in the route. Jumping is your choice: you can also walk across a portal like floor. Portals stay on the printed maze.

**Larger mazes.** Mazes of about 300 by 300 cells, including ones with portals and a key, must be solved well inside the 10 second limit of a test.
