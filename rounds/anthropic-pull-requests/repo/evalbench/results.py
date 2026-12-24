from dataclasses import dataclass, field


@dataclass
class CaseResult:
    case_id: str
    status: str                  # "passed", "failed", "error" or "skipped"
    output: str = ""
    cost_usd: float = 0.0
    detail: str = ""
    tags: tuple = ()


@dataclass
class RunSummary:
    name: str
    model: str
    results: list = field(default_factory=list)

    def count(self, status):
        return sum(r.status == status for r in self.results)

    @property
    def pass_rate(self):
        ran = len(self.results) - self.count("skipped")
        return self.count("passed") / ran if ran else 0.0

    @property
    def cost_usd(self):
        return sum(r.cost_usd for r in self.results)
