# evalbench

Prompt and model changes to the support assistant go through here before they ship. evalbench runs a prompt against a list
of cases, grades each answer, and reports the pass rate and the bill.

## Getting started

    .venv/bin/python -m evalbench.cli run configs/support.json --out runs/old.json     # before your change
    .venv/bin/python -m evalbench.cli run configs/support.json --out runs/new.json     # after it
    .venv/bin/python -m evalbench.cli compare runs/old.json runs/new.json
    .venv/bin/python scripts/ci_gate.py runs/new.json --min-pass-rate 0.9
    .venv/bin/python -m pytest

You don't need an API key on your machine. The command line uses `FakeModel`, which echoes simple answers, and the HTTP
client is passed in by the service that hosts evalbench.

## How it fits together

    dataset (.jsonl) + config (.json) -> runner -> graders -> RunSummary -> report, store, compare, CI gate

- `evalbench/runner.py` runs the cases, `graders.py` judges answers, `pricing.py` turns tokens into dollars.
- `evalbench/client.py` is the model interface. `config.py` and `dataset.py` read the inputs.
- `evalbench/store.py`, `report.py` and `compare.py` work with finished runs.

## Docs

- [Configuration](docs/configuration.md): every setting and grader.
- [Datasets](docs/datasets.md): the case format and where cases come from.
- [Running in CI](docs/ci.md): how the gate is wired up.

## Contributing

Keep the standard library as the only dependency. New graders go in `graders.py` with a line in the configuration doc.
Prices change: update `pricing.py` and say where the number came from in the pull request.
