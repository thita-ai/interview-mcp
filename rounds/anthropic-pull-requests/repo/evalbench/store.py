import json
from dataclasses import asdict
from pathlib import Path

from .results import CaseResult, RunSummary


def save_run(summary, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(summary), indent=1))


def load_run(path):
    data = json.loads(Path(path).read_text())
    results = [CaseResult(**{**row, "tags": tuple(row["tags"])}) for row in data["results"]]
    return RunSummary(data["name"], data["model"], results)
