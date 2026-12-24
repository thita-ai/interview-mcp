This is a small job scheduler that other people in the company depend on. They have sent in five reports, in `BUG_REPORTS.md`. The tests that are here all pass.

Find the cause of each report and fix it. `README.md` says how the scheduler is meant to behave; a fix has to hold for everything it says, not only for the example in the report. Writing a test that shows a problem before you fix it is a good habit, and the clock is passed in, so no test needs to sleep.

Run the tests with `.venv/bin/python -m pytest`. When you are done, say "next part".
