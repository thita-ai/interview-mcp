# Building a round

A round must feel like the real one: same length, same amount of code, same kinds of problem, same rules about AI. `rounds/movie-reviews` is the example to follow. Rules that aren't obvious are explained here.

[FORMAT.md](FORMAT.md) is the format itself. This page is how to write a good one for Thita.

## Folder

    rounds/<id>/
      round.json
      repo/                       what the learner gets at the start: code, README.md, requirements.txt if it needs packages,
                                  and the MIT LICENSE file, copied from another round
      parts/1/brief.md            what the learner is asked, in plain words
      parts/1/visible/tests/      tests they can see (copied in when the part opens)
      parts/1/hidden/tests/       more tests, run on submit and on "next part"
      parts/2/...                 later parts, if the real round has them
      solution/                   files laid over the finished repo: every part correct
      tempting/                   files laid over it: passes every visible test, fails some hidden ones

Test files are `test_*.py` in `tests/`, with different file names in visible and hidden and in each part. `tests/base.py` or `tests/conftest.py` for helpers belong in `repo/tests/`.

## round.json

| Field | Notes |
|---|---|
| `id`, `company`, `title`, `label` | `title` must match `thita_mcp/companies.json` exactly. `label` is what learners see: "Asked at LinkedIn" when a report describes this task, "Interview format at Stripe" when we only know the format |
| `kind` | `debug` or `build`. Code reviews are `debug` |
| `type` | What the learner picks first: `ai-debugging`, `ai-coding`, `code-review`, `fde-debugging`, `fde-coding` or `fde-evals` |
| `access` | `free` or `paid`. Paid rounds are never put in this repository |
| `skills`, `teaser` | Up to four skills, and one sentence that gives nothing away. Both are shown in the picker |
| `explain` | FDE rounds only: `to` (name and role), `ask` (one line) and `must`, the points a good message covers. Learners see the points only after submitting |
| `minutes`, `level` | From `companies.json`. `level`: `full`, `chat`, `explain`, `interviewer` |
| `runner` | `pytest`, `django`, or `null` when there is nothing to run |
| `parts` | Number of parts |
| `seconds_per_test`, `test_seconds` | Optional limits for one test (10) and the whole run (90). A test with its own time budget needs `seconds_per_test` at least one and a half times that |
| `protected` | Files the learner may not change for scoring, such as settings |
| `failing_at_start` | How many visible part 1 tests fail before any work |
| `real_round` | One or two sentences on what the real round is like, and where ours differs (for example "the real one is in Java") |
| `sources` | Links to the company's own pages only. Everything else is "our research", without names or links |
| `judge_note` | Optional line shown with the judge's result |
| `areas` | One per bug or behaviour: `name` (neutral, gives nothing away), `part`, `tests` (function or class names, visible and hidden), `where`, `cause`, `fix`. For something built, `cause` says what usually goes wrong and `fix` what a good answer does |
| `review` | Only for code reviews. `verdict`: `approve` or `request changes`, or a list with one for each pull request in order. `issues`: `title`, `file`, `lines` [first, last] in the new file, `also` (other fair places to raise it, as a list of `file` and `lines`), `pr` if there are several, `severity` (`blocker`, `major`, `minor`), and `why`: one to four plain sentences saying what goes wrong. The learner's AI matches comments to `title` and `why` by meaning, so state the harm clearly, and make sure two issues can't be confused. `lines` should be the exact lines to look at, not the whole function |

For a review, put the change in `repo/pull_requests/<n>/description.md` and `change.diff`. With one request, leave the code in its changed state and use `pr` 0 for issues. The code around the change should be big enough that some problems only show when you read beyond the diff.

## What makes it real

- **Size.** Match the report. A repo round is usually 8 to 20 files and 400 to 1,200 lines, with working code around the broken part.
- **Bugs are of kinds people report,** and each needs reading at least two files. Small fix, real search. No typos, no swapped operator that jumps out, no comment near it, no bug named in a test, variable or commit.
- **Failing tests show the symptom, not the cause.** Names say what should happen.
- **The README is the contract** where the real round has one. Every hidden test must follow from the README or the brief. If a fair reader could disagree, reword it.
- **Hidden tests** check edge cases, the tempting wrong fix, and that nothing else broke. Never private helpers or one particular design. Learners may structure the code their own way, so test only names the brief gives.
- **No flaky tests.** Pass in clocks and random sources. Use real threads only when there is no other way, and prove it fails without the lock every time.
- **Our own work.** Never copy wording or code from a report or prep site. Same format and difficulty, new code. Open-source code keeps its licence file and is credited in `real_round`.
- Everyday, readable code with a few honest rough edges. Not a toy, not a puzzle. Comments explain only what a real codebase would.
- Only the standard library unless the real round uses a framework. Pin major versions.
- Python 3.12 or later. No network at test time.

## Wording for learners

Plain, short sentences. No hype, no em dashes. `cause` and `fix` are one or two sentences that teach, because learners read them right after failing.

## Before you say it's done

    python tests/test_rounds.py <id>        # must say ok. For a round outside this repo: thita-interview-mcp check <folder>
    # The coordinator checks the AI rules for your round afterwards.

Then read your own round as the learner: start it with the engine in a temp folder, look only at what they get, and check that the time is right. Say honestly how long you think it takes and what you're unsure about.
