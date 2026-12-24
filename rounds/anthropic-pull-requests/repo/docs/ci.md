# Running in CI

The pipeline runs the suite and then `scripts/ci_gate.py` on the saved run. The gate fails on a low pass rate, and also
when any case ended in `error`, because a run that could not finish says nothing about the prompt.

Runners are long-lived and keep the workspace between jobs, so nothing is set up twice. Only the newest commit is
built, and older jobs are stopped.

`compare` against the last run on the main branch lists the cases that stopped passing, and exits with 1 if there are any.
