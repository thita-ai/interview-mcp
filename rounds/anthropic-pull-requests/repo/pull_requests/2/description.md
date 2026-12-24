# 2. Cache model answers on disk

We keep paying for the same answers while working on graders and reports. With `--cache`, answers are stored, one file each, and reused.

Running something you've run before should give the same results and cost nothing. A stored answer is only used when the
request is the same. Without `--cache`, nothing changes.

This branch is checked out in your folder.
