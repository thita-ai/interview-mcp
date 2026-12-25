# The interview round format, version 1

A round is a folder. Anyone can write one, and any tool can run one. This page is the whole format, so you can use it for your own hiring, teaching or practice without using our tool.

It exists because interviews changed. Companies hand people a codebase, a clock and sometimes an AI, or put them in front of a customer with a broken system. There was no shared way to write that kind of task down, check that it's fair, or say what a result means.

## What every round says

| Question | Where |
|---|---|
| What kind of round is it? | `type` |
| How long, and in how many parts? | `minutes`, `parts` |
| What may the AI do? | `level`: `full`, `chat`, `explain` or `interviewer` |
| How close is it to a real interview? | `label` and `real_round`: what was reported, and what the author made up |
| What is scored? | `areas`: a name, its tests, and the cause and fix to show afterwards |
| What does the person have to explain? | `explain`: who to, and the points a good message covers |

## Round types

| `type` | The person | Scored by |
|---|---|---|
| `ai-debugging` | Fixes code they've never seen | Tests |
| `ai-coding` | Builds something, often in parts | Tests |
| `code-review` | Judges a change | Known problems found, and a verdict |
| `fde-debugging` | Fixes a customer's problem, then tells the customer | Tests, and points covered |
| `fde-coding` | Builds while the customer's rules change | Tests, and points covered |
| `fde-evals` | Decides if a client's AI is good enough, and says why | Tests on unseen rows, and points covered |

FDE is short for Forward Deployed Engineer: an engineer who builds inside a customer's company.

## The folder

    <id>/
      round.json                  what this page describes
      repo/                       what the person gets, with a LICENSE
      parts/1/brief.md            the task, in plain words
      parts/1/visible/tests/      tests they can see
      parts/1/hidden/tests/       more tests, run when they submit
      parts/2/...                 opens when part 1 passes
      solution/                   laid over repo: everything right
      tempting/                   laid over repo: passes every visible test, fails some hidden ones

The fields and their limits are in [`round.schema.json`](thita_mcp/round.schema.json). A small one:

```json
{
 "id": "late-orders",
 "type": "fde-debugging",
 "company": "Practice",
 "title": "Orders marked late by mistake",
 "label": "Practice",
 "kind": "debug",
 "skills": ["Time zones", "Reading a repo"],
 "teaser": "A shop says half its orders are late. They aren't.",
 "minutes": 45, "level": "chat", "runner": "pytest", "parts": 1, "failing_at_start": 2,
 "real_round": "Written for practice. No company is known to ask this.",
 "sources": [],
 "areas": [{"name": "Due times", "part": 1, "tests": ["TestDue"], "where": "orders/due.py",
            "cause": "Due times were compared in two different time zones.", "fix": "Convert both to UTC first."}],
 "explain": {"to": "Sam, shop manager", "ask": "Tell them what happened to their orders.",
             "must": [{"id": "impact", "say": "how many orders were wrong"},
                      {"id": "now", "say": "what is different from today"}]}
}
```

## What makes a round fair

A checker can prove the first four. The rest are promises an author makes.

1. The start fails exactly the tests it says it fails.
2. The solution passes everything, three times in a row.
3. A believable wrong answer passes what the person can see and fails what they can't.
4. The person's files don't give the answer away.
5. Every hidden test follows from the brief or the README. If a fair reader could disagree, the wording changes.
6. Somebody who didn't write it finished it in the time.
7. `real_round` says honestly which parts were reported and which were made up.
8. Nothing is copied from a live assessment.

Check yours:

```bash
uvx thita-interview-mcp check path/to/your-round
```

It runs the round's own tests on your computer, so check only rounds you wrote or have read.

## Marking the message

Whoever marks it, a person or an AI, answers yes or no for each point and must quote the exact words that earn a yes. No quote means no. The points are shown to the person only after they submit.

## What a result says

Points per area, time used, the AI help allowed, and points covered in the message. It doesn't say "pass" or "hire": that depends on the job, and a round can't know it.

## Using other people's rounds

Put them in a folder and name it in `THITA_PACKS`. They appear in the picker beside ours, marked free.

## Changing the format

New optional fields can arrive in version 1. Anything that would change the meaning of an old round makes version 2. Propose a change with an issue that shows a round the format can't express.
