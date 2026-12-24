"""Parts, code reviews, result links and company lookup, on a tiny made-up round."""
import base64
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
tmp = Path(tempfile.mkdtemp())
os.environ |= {"THITA_ROUNDS": str(tmp / "rounds"), "THITA_HOME": str(tmp / "home")}
sys.path.insert(0, str(ROOT))
from thita_mcp import companies, engine, review  # noqa: E402

R = tmp / "rounds/tiny"


def put(path, text):
    p = R / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def fails(fn, text):
    try:
        fn()
    except engine.RoundError as e:
        assert text in str(e), e
    else:
        raise AssertionError(f"should have failed: {text}")


put("round.json", json.dumps({
    "id": "tiny", "company": "Test", "title": "Tiny", "label": "Test", "kind": "build", "minutes": 30, "level": "chat", "parts": 2, "runner": "pytest",
    "real_round": "", "sources": [], "failing_at_start": 1,
    "areas": [{"name": "Add", "part": 1, "tests": ["test_add", "test_add_negative"], "where": "m.py", "cause": "c", "fix": "f"},
              {"name": "Double", "part": 2, "tests": ["test_double"], "where": "m.py", "cause": "c", "fix": "f"}],
    "review": {"verdict": "request changes", "issues": [
        {"title": "A", "file": "m.py", "lines": [2, 2], "also": [{"file": "n.py", "lines": [7, 7]}], "severity": "blocker", "why": "raises on every call"},
        {"title": "B", "file": "m.py", "lines": [9, 9], "severity": "minor", "why": "slow"}]}}))
put("repo/m.py", "def add(a, b):\n    raise NotImplementedError\n")
put("parts/1/brief.md", "Write add.\n")
put("parts/2/brief.md", "Write double.\n")
put("parts/1/visible/tests/test_one.py", "from m import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")
put("parts/1/hidden/tests/test_one_more.py", "import pytest\nfrom m import add\n\n@pytest.mark.parametrize('a', [-1, -2])\ndef test_add_negative(a):\n    assert add(a, 0) == a\n")
put("parts/2/visible/tests/test_two.py", "def test_double():\n    from m import double\n    assert double(2) == 4\n")

r, s = engine.start("tiny", str(tmp / "w"))
code = tmp / "w/m.py"
assert engine.next_part()[2] is None and engine.load()["part"] == 1
code.write_text("def add(a, b):\n    return abs(a) + b\n")
rows = engine.next_part()[1]
assert rows == [{"area": "Add", "part": 1, "passed": 1, "total": 2}], rows      # one bad case fails the whole test
code.write_text("def add(a, b):\n    return a + b\n")
assert engine.next_part()[2] == "Write double." and (tmp / "w/tests/test_two.py").exists()
fails(lambda: engine.next_part(), "last part")
(tmp / "w/tests/test_mine.py").write_text("def test_x(): pass\n")
fails(lambda: engine.log_finding("m.py", 2, "bad", "blocker"), "Say what is wrong")
fails(lambda: engine.log_finding("m.py", 2, "this raises every single time", "huge"), "Severity")
engine.log_finding("./m.py", 4, "this raises every single time", "blocker")
engine.log_finding("m.py", 9, "something odd about this line", "minor", pr=2)
engine.log_finding("m.py", 50, "I would rename this function", "minor")
fails(lambda: engine.submit(), "verdict")
r, s = engine.submit("approve")
assert s["submitted"]["review"] is None and "raises on every call" in review.task(s, r)
entry = lambda n, yes=(), no=(): {"finding": n, "describes": list(yes), "denies": list(no)}
for bad in ([], [entry(1, "A"), entry(2)], [entry(1), entry(1), entry(2), entry(3)], [entry(9)], [entry(1, "Z"), entry(2), entry(3)], [entry(True), entry(2), entry(3)]):
    fails(lambda: engine.mark(bad), "omment")
s = engine.mark([entry(1, "a"), entry(2, no=["B"]), entry(3)])
got = s["submitted"]
assert [x["found"] for x in got["review"]["issues"]] == [True, False] and got["review"]["right_verdicts"] == [False]
assert engine.mark([entry(1), entry(2, "B"), entry(3)])["submitted"] == got, "marking happens once"
text = "\n".join(review.report(s, r, got["review"]))
assert "says this is fine, but" in text and "not on our list" in text and "1 of 2" in text
assert [(x["passed"], x["total"]) for x in got["rows"]] == [(2, 2), (0, 1)] and not got["tests_changed"] and got["files"] == ["m.py"]
packed = engine.result_link(s).split("#")[1]
data = json.loads(base64.urlsafe_b64decode(packed + "=" * (-len(packed) % 4)))
assert data["areas"] == [[2, 2], [0, 1]] and data["part"] == 2 and "return a" not in json.dumps(data)
assert engine.submit("request changes")[1]["submitted"] == got, "asking again gives the same result"
two = {"review": {"verdict": ["approve", "request changes"]}}
assert review.read_verdicts(two, "PR 1: approve, #2 request changes") == ["approve", "request changes"] == review.read_verdicts(two, "Approve; Request_changes")
assert review.read_verdicts(two, "approve") is None and review.read_verdicts(two, "approve, maybe") is None and review.read_verdicts(two, "") is None
one = {"id": "x", "parts": 2, "review": {"verdict": "approve", "issues": [{"title": "A", "file": "m.py", "lines": [2, 2], "severity": "blocker", "why": ""}]}}
real, engine.spec = engine.spec, lambda _: one
engine.save({**s, "submitted": None, "findings": [], "round": "x"})   # a round with one pull request
engine.log_finding("m.py", 2, "this raises every single time", "blocker", pr=1)
assert engine.load()["findings"][0]["pr"] == 0, "with one pull request its number doesn't matter"
one["review"].update(verdict=["approve", "approve"], issues=[{**one["review"]["issues"][0], "pr": 2}])
fails(lambda: engine.log_finding("m.py", 2, "this raises every single time", "blocker"), "which pull request")
fails(lambda: engine.log_finding("m.py", 2, "this raises every single time", "blocker", pr=3), "which pull request")
engine.spec = real
assert "Bug squash" in companies.describe("stripe") and "Block" in companies.describe("cash app")
fails(lambda: companies.describe("a"), "Which company")
fails(lambda: companies.describe(""), "Which company")
print("ALL GOOD")
