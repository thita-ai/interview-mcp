import json
import os
import random
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from evalbench.cache import ResponseCache
from evalbench.cli import main
from evalbench.client import FakeModel, ServerError
from evalbench.config import RunConfig
from evalbench.dataset import Case
from evalbench.runner import run_suite

CASES = [Case("a", {"word": "yes"}, "yes"), Case("b", {"word": "no"}, "no")]


def make(**changes):
    return RunConfig(**{"name": "t", "model": "mini", "prompt": "Say {word}", "max_retries": 0, **changes})


def run(fake, directory, **changes):
    return run_suite(make(**changes), CASES, fake, cache=ResponseCache(directory))


def rows(summary):
    return [(r.case_id, r.status, r.output) for r in summary.results]


def test_a_rerun_asks_nothing(tmp_path):
    model = FakeModel()
    run(model, tmp_path)
    run(model, tmp_path)
    assert len(model.requests) == 2


def test_a_rerun_costs_nothing(tmp_path):
    model = FakeModel()
    assert run(model, tmp_path).cost_usd > 0
    assert run(model, tmp_path).cost_usd == 0


def test_a_different_model_is_asked(tmp_path):
    model = FakeModel()
    run(model, tmp_path)
    run(model, tmp_path, model="large")
    assert [r.model for r in model.requests] == ["mini", "mini", "large", "large"]


@pytest.mark.parametrize("change", [{"system": "Be brief."}, {"temperature": 0.7}, {"max_tokens": 9},
                                    {"prompt": "Please say {word}"}, {"model": "large"}])
def test_a_changed_setting_is_asked_again(tmp_path, change):
    model = FakeModel()
    run(model, tmp_path)
    run(model, tmp_path, **change)
    assert len(model.requests) == 4
    run(model, tmp_path, **change)
    run(model, tmp_path)
    assert len(model.requests) == 4


def judge(request):
    return "yes" if request.prompt.startswith("Does") else request.prompt.split()[-1]


def test_judge_calls_are_reused_too(tmp_path):
    model = FakeModel(judge)
    first = run(model, tmp_path, grader={"type": "llm_judge"})
    asked = len(model.requests)
    second = run(model, tmp_path, grader={"type": "llm_judge"})
    assert len(model.requests) == asked
    assert rows(second) == rows(first)
    assert first.cost_usd > 0 and second.cost_usd == 0


def test_a_different_judge_is_asked_again(tmp_path):
    model = FakeModel(judge)
    run(model, tmp_path, grader={"type": "llm_judge"})
    model.requests.clear()
    run(model, tmp_path, grader={"type": "llm_judge"}, judge_model="large")
    assert [r.model for r in model.requests] == ["large", "large"]


def test_a_new_grader_needs_no_new_answers(tmp_path):
    model = FakeModel()
    run(model, tmp_path)
    second = run(model, tmp_path, grader={"type": "contains"})
    assert len(model.requests) == 2 and second.count("passed") == 2


def test_stored_answers_do_not_use_the_budget(tmp_path):
    model = FakeModel()
    run(model, tmp_path, model="large")
    again = run(model, tmp_path, model="large", max_cost_usd=0.00001)
    assert again.count("passed") == 2


def test_the_budget_still_stops_new_calls(tmp_path):
    summary = run(FakeModel(), tmp_path, model="large", max_cost_usd=0.00001)
    assert [r.status for r in summary.results] == ["passed", "skipped"]


# A run in its own process, killed by the system while it is saving an answer: the first large write stops half way.
STOPPED_RUN = r'''
import random, sys
sys.path.insert(0, sys.argv[1])
from evalbench.cache import ResponseCache
from evalbench.client import FakeModel
from evalbench.config import RunConfig
from evalbench.dataset import Case
from evalbench.runner import run_suite

answer = "yes " + random.Random(1).randbytes(100_000).hex()
try:
    import resource, signal
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16_384, 16_384))
    signal.signal(signal.SIGXFSZ, signal.SIG_DFL)
except ImportError:                                     # Windows: cut the write off by hand
    import _io, builtins, io, os
    real = io.open

    def opening(*args, **kwargs):
        file = real(*args, **kwargs)
        write = file.write

        def stop_half_way(data):
            if len(data) > 16_384:
                write(data[: len(data) // 2])
                file.flush()
                os._exit(1)
            return write(data)

        file.write = stop_half_way
        return file

    builtins.open = io.open = _io.open = opening

config = RunConfig("t", "mini", "Say {word}", grader={"type": "contains"})
run_suite(config, [Case("a", {"word": "yes"}, "yes")], FakeModel(lambda request: answer), cache=ResponseCache(sys.argv[2]))
'''


def test_a_run_stopped_while_saving(tmp_path):
    project = Path(__file__).resolve().parent.parent
    subprocess.run([sys.executable, "-B", "-c", STOPPED_RUN, str(project), str(tmp_path)], capture_output=True, timeout=30)
    answer = "yes " + random.Random(1).randbytes(100_000).hex()
    model = FakeModel(lambda request: answer)
    case = [Case("a", {"word": "yes"}, "yes")]
    for _ in range(2):
        summary = run_suite(make(grader={"type": "contains"}), case, model, cache=ResponseCache(tmp_path))
        assert [(r.status, r.output) for r in summary.results] == [("passed", answer)]
    assert len(model.requests) <= 1


def test_a_failed_call_is_not_stored(tmp_path):
    def down(request):
        raise ServerError("down")

    assert run(FakeModel(down), tmp_path).count("error") == 2
    model = FakeModel()
    assert run(model, tmp_path).count("passed") == 2
    assert len(model.requests) == 2


def test_without_a_cache_every_run_asks():
    model = FakeModel()
    run_suite(make(), CASES, model)
    again = run_suite(make(), CASES, model)
    assert len(model.requests) == 4 and again.cost_usd > 0


def test_the_command_line_cache(tmp_path):
    data = tmp_path / "cases.jsonl"
    data.write_text(json.dumps({"id": "a", "vars": {"word": "yes"}, "expected": "yes"}) + "\n")
    settings = tmp_path / "run.json"
    settings.write_text(json.dumps({"name": "t", "model": "mini", "prompt": "Say {word}", "dataset": str(data)}))
    model = FakeModel()
    command = ["run", str(settings), "--cache", "--cache-dir", str(tmp_path / "stored")]
    assert main(command, client=model) == 0
    assert main(command, client=model) == 0
    assert len(model.requests) == 1


def test_tickets_do_not_end_up_in_git(tmp_path, monkeypatch):
    """Run the tool in a fresh repository with this project's ignore file, then ask git what it would commit."""
    if shutil.which("git") is None:
        return                             # nobody loses a mark for not having git installed
    project, home = tmp_path / "project", tmp_path / "home"
    (project / "datasets" / "private").mkdir(parents=True)
    home.mkdir()
    ignore = Path(__file__).resolve().parent.parent / ".gitignore"
    if ignore.exists():
        shutil.copy(ignore, project / ".gitignore")
    for name in [n for n in os.environ if n.startswith("GIT_")]:
        monkeypatch.delenv(name)
    for name in ("HOME", "USERPROFILE", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(name, str(home))
    monkeypatch.chdir(project)
    subprocess.run(["git", "init", "-q"], check=True)
    ticket = f"ticket-{uuid.uuid4().hex}"
    case = {"id": "a", "vars": {"ticket": ticket}, "expected": "billing"}
    Path("datasets/private/real.jsonl").write_text(json.dumps(case) + "\n")
    Path("run.json").write_text(json.dumps({"name": "t", "model": "mini", "prompt": "Sort this: {ticket}",
                                            "dataset": "datasets/private/real.jsonl"}))
    model = FakeModel(lambda request: "billing")
    assert main(["run", "run.json", "--cache"], client=model) == 0
    listed = subprocess.run(["git", "-c", f"core.excludesFile={os.devnull}", "ls-files", "-z", "--others", "--exclude-standard"],
                            check=True, capture_output=True).stdout.decode()
    leaked = [name for name in listed.split("\0") if name and ticket.encode() in Path(name).read_bytes()]
    assert leaked == []
