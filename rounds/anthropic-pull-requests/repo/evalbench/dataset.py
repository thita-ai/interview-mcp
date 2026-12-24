import json
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Case:
    id: str
    vars: dict
    expected: str = ""
    tags: tuple = field(default=())


def load_cases(path):
    cases, seen = [], set()
    with open(path) as f:
        for number, line in enumerate(f, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if row["id"] in seen:
                raise ValueError(f"line {number}: the id {row['id']} is used twice")
            seen.add(row["id"])
            cases.append(Case(row["id"], row.get("vars", {}), row.get("expected", ""), tuple(row.get("tags", []))))
    return cases
