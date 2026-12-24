from evalbench.client import FakeModel, ServerError
from evalbench.config import RunConfig
from evalbench.dataset import Case
from evalbench.runner import run_suite


def config(**changes):
    return RunConfig(**{"name": "t", "model": "mini", "prompt": "Say {word}", **changes})


def test_a_matching_answer_passes():
    summary = run_suite(config(), [Case("a", {"word": "yes"}, "yes")], FakeModel())
    assert summary.results[0].status == "passed"


def test_a_server_error_is_retried():
    fails = [ServerError("boom")]

    def reply(request):
        if fails:
            raise fails.pop()
        return "yes"

    summary = run_suite(config(), [Case("a", {"word": "yes"}, "yes")], FakeModel(reply))
    assert summary.results[0].status == "passed"


def test_the_budget_stops_new_cases():
    cases = [Case(str(i), {"word": "yes"}, "yes") for i in range(5)]
    summary = run_suite(config(model="large", max_cost_usd=0.00002), cases, FakeModel())
    assert summary.count("skipped") > 0
