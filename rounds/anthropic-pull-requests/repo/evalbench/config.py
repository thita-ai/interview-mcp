import json
from dataclasses import dataclass, field


@dataclass
class RunConfig:
    name: str
    model: str
    prompt: str
    system: str = ""
    temperature: float = 0.0
    max_tokens: int = 256
    grader: dict = field(default_factory=lambda: {"type": "exact"})
    defaults: dict = field(default_factory=dict)
    judge_model: str = "mini"
    max_cost_usd: float | None = None      # spending limit for one run
    max_retries: int = 2
    dataset: str = ""


def load_config(path):
    with open(path) as f:
        data = json.load(f)
    unknown = set(data) - set(RunConfig.__dataclass_fields__)
    if unknown:
        raise ValueError(f"unknown settings: {', '.join(sorted(unknown))}")
    return RunConfig(**data)
