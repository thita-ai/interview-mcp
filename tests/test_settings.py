"""A right answer scores full marks whatever Python settings lie around it. Found on 23 Dec 2026: a setup.py in the home folder scored it 0. Needs the internet."""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
base = Path(tempfile.mkdtemp())
(base / "home").mkdir()
os.environ["THITA_HOME"] = str(base / "home" / ".thita")
from thita_mcp import engine  # noqa: E402

ABOVE = {"setup.py": "", "pytest.ini": "[pytest]\naddopts = --collect-only\n", "tox.ini": "[pytest]\npython_files = nothing.py\n",
         "setup.cfg": "[tool:pytest]\naddopts = --cov=x\n", "pyproject.toml": "[tool.pytest.ini_options]\naddopts = \"--cov=cache\"\n", "conftest.py": "raise SystemExit('read a stranger file')\n"}
for name, text in ABOVE.items():
    for place in (base, base / "home"):
        (place / name).write_text(text)
rounds = [r for r in engine.all_rounds() if r.get("runner") == "pytest"]


def right_answer(r):
    """Set up beside those files, put the right answer in, and score it. Then again with the same files inside the round, and with an emptied .venv."""
    folder, root = base / "home" / r["id"], engine.root_of(r["id"])
    folder.mkdir()
    engine.overlay(root / "repo", folder)
    for n in range(1, r["parts"] + 1):
        engine.overlay(root / "parts" / str(n) / "visible", folder)
    engine.overlay(root / "solution", folder)
    engine.install(folder, r)
    out = []
    for step in ("above", "inside", "emptied .venv"):
        if step == "inside":
            for name, text in ABOVE.items():
                (folder / name).write_text(text)
        if step == "emptied .venv":
            for name in ("pytest", "_pytest"):
                shutil.rmtree(next((folder / ".venv").glob(f"lib/python*/site-packages/{name}")))
        rows, ran = engine.score(folder, r, r["parts"])
        if not ran or any(x["passed"] < x["total"] for x in rows):
            out.append((r["id"], step, ran, rows))
        if step == "above":                       # the command the learner is told to use works there too
            cmd = subprocess.run([".venv/bin/python", "-m", "pytest", "-q"], cwd=folder, capture_output=True, text=True)
            meant = r["id"] == "meta-maze-solver" and "1 failed" in cmd.stdout and "test_winding" in cmd.stdout      # that test is wrong on purpose
            if cmd.returncode and not meant:
                out.append((r["id"], "terminal", cmd.stdout[-600:] + cmd.stderr[-600:]))
    return out


with ThreadPoolExecutor(4) as pool:
    wrong = [x for xs in pool.map(right_answer, rounds) for x in xs]
for x in wrong:
    print(x)
assert len(rounds) == 8 and not wrong

# a .venv the learner built themselves: said plainly, with the way out
folder = base / "home" / rounds[0]["id"]
shutil.rmtree(folder / ".venv")
subprocess.run([sys.executable, "-m", "venv", "--without-pip", ".venv"], cwd=folder, check=True)
try:
    engine.score(folder, rounds[0], 1)
    raise AssertionError("should have failed")
except engine.RoundError as e:
    assert "Move or delete that .venv" in str(e), e
print("ALL GOOD")
