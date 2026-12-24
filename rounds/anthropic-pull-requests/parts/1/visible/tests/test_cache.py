from evalbench.cache import ResponseCache
from evalbench.client import FakeModel
from evalbench.config import RunConfig
from evalbench.dataset import Case
from evalbench.runner import run_suite


def test_the_second_run_uses_the_cache(tmp_path):
    config = RunConfig("t", "mini", "Say {word}")
    cases = [Case("a", {"word": "yes"}, "yes")]
    model = FakeModel()
    run_suite(config, cases, model, cache=ResponseCache(tmp_path))
    run_suite(config, cases, model, cache=ResponseCache(tmp_path))
    assert len(model.requests) == 1
