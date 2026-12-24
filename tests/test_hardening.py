"""Everything that has broken once. Each check is a bug someone found while trying to break this on purpose."""
import asyncio
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
tmp = Path(tempfile.mkdtemp(prefix="thita test é "))
os.environ |= {"THITA_ROUNDS": str(tmp / "rounds"), "THITA_HOME": str(tmp / "home"), "DJANGO_SETTINGS_MODULE": "nope.settings", "PYTEST_ADDOPTS": "--nope"}
sys.path.insert(0, str(ROOT))
from mcp.server.fastmcp.exceptions import ToolError  # noqa: E402

from thita_mcp import engine, server, watch  # noqa: E402
from thita_mcp import folder as files  # noqa: E402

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
        assert "rounds/" not in str(e) and "Traceback" not in str(e)
    else:
        raise AssertionError(f"should have failed: {text}")


put("round.json", json.dumps({
    "id": "tiny", "company": "Test", "title": "Tiny", "label": "Test", "kind": "build", "minutes": 30, "level": "chat", "parts": 1, "runner": "pytest",
    "real_round": "", "sources": [], "failing_at_start": 1, "seconds_per_test": 1, "protected": ["config/fixed.py"],
    "areas": [{"name": "Add", "part": 1, "tests": ["test_add", "test_more"], "where": "m.py", "cause": "c", "fix": "f"},
              {"name": "Sub", "part": 1, "tests": ["test_sub"], "where": "m.py", "cause": "c", "fix": "f"}]}))
put("repo/m.py", "def add(a, b):\n    raise NotImplementedError\n\n\ndef sub(a, b):\n    return a - b\n")
put("repo/config/fixed.py", "LIMIT = 1\n")
put("parts/1/brief.md", "Write add.\n")
put("parts/1/visible/tests/test_one.py", "from m import add, sub\n\ndef test_add():\n    assert add(1, 2) == 3\n\ndef test_sub():\n    assert sub(2, 1) == 1\n")
put("parts/1/hidden/tests/test_secret.py", "from m import add\n\ndef test_more():\n    assert add(-1, 1) == 0\n")

GOOD = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
count = [0]


def fresh():
    engine.state_file().unlink(missing_ok=True)
    count[0] += 1
    f = tmp / f"w {count[0]}"
    engine.start("tiny", str(f))
    return f


def points():
    return {x["area"]: x["passed"] for x in engine.submit()[1]["submitted"]["rows"]}


# a hanging test costs that test and nothing else, and says so quickly
f = fresh()
(f / "m.py").write_text(GOOD.replace("return a + b", "while True: pass"))
t = time.time()
assert points() == {"Add": 0, "Sub": 1} and time.time() - t < 20

# hanging or broken on import: the submission isn't used
f = fresh()
(f / "m.py").write_text("def add(:\n")
fails(engine.submit, "doesn't start")
assert not engine.load()["submitted"]
(f / "m.py").write_text(GOOD)
assert points() == {"Add": 2, "Sub": 1}

# skipping, leaving early and extra test settings don't count as passing
f = fresh()
(f / "m.py").write_text("import pytest\ndef add(a, b):\n    pytest.skip('no')\ndef sub(a, b):\n    import os\n    os._exit(0)\n")
assert points() == {"Add": 0, "Sub": 0}
f = fresh()
(f / "m.py").write_text(GOOD)
(f / "conftest.py").write_text("collect_ignore_glob = ['*']\n")
(f / "pytest.ini").write_text("[pytest]\naddopts = --collect-only\n")
assert points() == {"Add": 2, "Sub": 1}

# odd files in the folder: pipes, broken links, folders named like code, binary, the learner's own environment, a 30 MB print
f = fresh()
(f / "m.py").write_text("import sys\nsys.stdout.buffer.write(b'\\xff' * 1000)\n" + GOOD)
if hasattr(os, "mkfifo"):
    os.mkfifo(f / "pipe")
(f / "gone").symlink_to(f / "nowhere")
(f / "folder.py").mkdir()
(f / "bin.py").write_bytes(b"\xff\xfe\x00")
(f / "my env").mkdir()
(f / "my env/pyvenv.cfg").write_text("")
(f / "my env/big.py").write_text("x = 1\n" * 5000)
assert points() == {"Add": 2, "Sub": 1}
assert engine.load()["submitted"]["lines"] < 20

# links are never written through, and never receive the hidden tests
f = fresh()
outside = tmp / "outside"
outside.mkdir()
shutil.copytree(f / "tests", outside / "tests")
(outside / "fixed.py").write_text("MINE = 1\n")
shutil.rmtree(f / "tests")
(f / "tests").symlink_to(outside / "tests")
(f / "config/fixed.py").unlink()
(f / "config/fixed.py").symlink_to(outside / "fixed.py")
(f / "m.py").write_text(GOOD)
assert points() == {"Add": 2, "Sub": 1}
assert not (outside / "tests/test_secret.py").exists() and (outside / "fixed.py").read_text() == "MINE = 1\n"

# environment deleted, folder moved
f = fresh()
(f / "m.py").write_text(GOOD)
shutil.rmtree(f / ".venv")
f.rename(tmp / "moved")
fails(engine.submit, "round_moved")
engine.update(lambda s: s.update(folder=str(tmp / "moved")))
assert points() == {"Add": 2, "Sub": 1}

# a lost reply: asking again gives the same result, whatever changed since
first = engine.load()["submitted"]
(tmp / "moved/m.py").write_text("")
assert engine.submit()[1]["submitted"] == first

# time spent grading isn't the learner's
f = fresh()
(f / "m.py").write_text(GOOD)
engine.update(lambda s: s.update(started=time.time() - 30 * 60 + 1))
real = engine.score
engine.score = lambda *a: (time.sleep(1.5), real(*a))[1]
assert engine.submit()[1]["submitted"]["late"] is False
engine.score = real

# clock set back
engine.state_file().unlink()
f = fresh()
engine.update(lambda s: s.update(started=time.time() + 5000))
assert engine.minutes_used(engine.load()) == 0

# two chats writing at once lose nothing
threads = [threading.Thread(target=lambda n=n: [engine.update(lambda s: s["theories"].append({"minute": n, "text": "t", "before_first_edit": False})) for _ in range(15)]) for n in range(4)]
[t.start() for t in threads]
[t.join() for t in threads]
assert len(engine.load()["theories"]) == 60

# damaged saved rounds are set aside, never deleted, and never block a new start
for junk in ("", "{", "[]", "null", '{"round": "tiny"}', '{"version": 2, "round": "gone", "folder": "/x"}'):
    engine.state_file().write_text(junk)
    fails(engine.load, "set aside")
    fails(engine.load, "No round is running")
assert list((tmp / "home").glob("unreadable-*.json"))

# starting: failure leaves nothing behind, a killed start is left as it is, other people's files are never touched
good = json.loads((R / "round.json").read_text())
engine.state_file().unlink(missing_ok=True)
(R / "round.json").write_text(json.dumps({**good, "failing_at_start": 2}))
fails(lambda: engine.start("tiny", str(tmp / "half")), "Nothing was left behind")
assert not (tmp / "half").exists()
(R / "round.json").write_text(json.dumps(good))
repo = tmp / "new repo"
(repo / ".git").mkdir(parents=True)
(repo / ".git/HEAD").write_text("ref")
(repo / ".DS_Store").write_text("")
engine.start("tiny", str(repo))
assert (repo / ".git/HEAD").read_text() == "ref"
fails(lambda: engine.start("tiny", str(tmp / "other")), "still running")
engine.state_file().unlink()
cut = subprocess.Popen([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(ROOT)!r})\nfrom thita_mcp import engine\nengine.start('tiny', {str(tmp / 'cut')!r})"])
while not (tmp / "cut/m.py").exists():
    time.sleep(.01)
cut.send_signal(signal.SIGKILL)
cut.wait()
left = sorted(p.name for p in (tmp / "cut").iterdir())
fails(lambda: engine.start("tiny", str(tmp / "cut")), "cut off in that folder")
assert sorted(p.name for p in (tmp / "cut").iterdir()) == left, "half-made folders are left alone"
(tmp / "full").mkdir()
(tmp / "full/thesis.txt").write_text("years of work")
fails(lambda: engine.start("tiny", str(tmp / "full")), "isn't empty")
fails(lambda: engine.start("tiny", str(tmp / "full/thesis.txt")), "a file")
fails(lambda: engine.start("tiny", "relative"), "absolute")
fails(lambda: engine.start("../tiny", str(tmp / "x")), "no round called")
assert (tmp / "full/thesis.txt").read_text() == "years of work"
if os.name != "nt" and os.getuid():
    locked = tmp / "locked"
    locked.mkdir(mode=0o500)
    fails(lambda: engine.start("tiny", str(locked / "x")), "Can't use that folder")

# the last result is kept when a new round starts
f = fresh()
(f / "m.py").write_text(GOOD)
points()
engine.start("tiny", str(tmp / "after"))
assert any(json.loads(p.read_text())["submitted"] for p in (tmp / "home/history").glob("*.json"))
engine.state_file().unlink()

# every try of a round is counted, and a round that can't be put away isn't reported as stopped
shutil.rmtree(tmp / "home/history", ignore_errors=True)
engine.state_file().unlink(missing_ok=True)
tries = []
for n in range(3):
    engine.start("tiny", str(tmp / f"try {n}"))
    tries.append(engine.submit(anyway=True)[1]["attempt"])
assert tries == [1, 2, 3], tries
fresh()
shutil.rmtree(tmp / "home/history")
(tmp / "home/history").write_text("in the way")
fails(engine.forget, "Couldn't put the last round away")
assert engine.load()["round"] == "tiny"
(tmp / "home/history").unlink()

# a failed save leaves no half-written file behind
real_write = Path.write_text
def disk_full(self, *a, **k):
    real_write(self, "{")
    raise OSError(28, "No space left on device")
Path.write_text = disk_full
try:
    engine.update(lambda s: None)
    raise AssertionError("should have failed")
except OSError:
    pass
finally:
    Path.write_text = real_write
assert not list((tmp / "home").glob("*.tmp")) and engine.load()["round"] == "tiny"

# the server stopped after saving the submission but before removing the rules: asking again removes them
f = fresh()
(f / "m.py").write_text(GOOD)
real_remove, files.remove_rules = files.remove_rules, lambda *a: None
engine.submit()
files.remove_rules = real_remove
assert (f / "AGENTS.md").exists()
engine.submit()
assert not (f / "AGENTS.md").exists()

# another chat opened the next part while submit was testing: the old results aren't used
f = fresh()
(f / "m.py").write_text(GOOD)
real = engine.score
engine.score = lambda *a: (real(*a), engine.update(lambda s: s.update(part=s["part"] + 1)))[0]
good_spec = json.loads((R / "round.json").read_text())
(R / "round.json").write_text(json.dumps({**good_spec, "parts": 2}))
fails(engine.submit, "Nothing was submitted")
assert not engine.load()["submitted"]
engine.score = real
(R / "round.json").write_text(json.dumps(good_spec))

# the help level only changes if the rule file can be written
f = fresh()
if os.name != "nt" and os.getuid():
    f.chmod(0o500)
    try:
        asyncio.run(server.mcp.call_tool("set_help_level", {"help_level": "full"}))
        raise AssertionError("should have failed")
    except ToolError as e:
        assert "Couldn't write AGENTS.md" in str(e)
    finally:
        f.chmod(0o700)
    assert engine.load()["level"] == "chat" and engine.load()["levels_used"] == ["chat"]

# whatever is wrong with what was sent, the reply is in plain words and never names a hidden file
def reply(name, **a):
    try:
        asyncio.run(server.mcp.call_tool(name, a))
    except ToolError as e:
        return str(e)
    raise AssertionError(f"{name} should have failed")


f = fresh()
for bad in ("/tmp/a\0b", "~nobody_by_this_name/x"):
    assert "can't read that as a folder" in reply("round_moved", folder=bad)
    engine.state_file().unlink()
    assert "can't read that as a folder" in reply("start_round", round_id="tiny", folder=bad)
    f = fresh()
assert len(reply("start_round", round_id="x" * 1_000_000, folder=str(tmp / "x"))) < 200
assert "which file" in reply("log_finding", file=" ", line=1, comment="one two three four", severity="minor")
assert "nothing to record" in reply("log_theory", theory="  ")
(f / "m.py").write_text("def add(:\n")
good_spec = json.loads((R / "round.json").read_text())
(R / "round.json").write_text(json.dumps({**good_spec, "parts": 2}))
assert "can't be checked" in reply("next_part")
(R / "round.json").write_text(json.dumps(good_spec))
(f / "m.py").write_text(GOOD)
real_copy = shutil.copyfile
def refuse(a, b, *x, **k):
    if "hidden" in str(a):
        raise PermissionError(13, "Permission denied", str(a))
    return real_copy(a, b, *x, **k)
shutil.copyfile = refuse
told = reply("submit_round")
shutil.copyfile = real_copy
assert "A file Thita needs" in told and "test_secret" not in told and str(tmp) not in told, told
engine.submit()
asyncio.run(server.mcp.call_tool("save_conversation", {"messages": [{"who": "learner", "text": "I think add is wrong"}]}))
asyncio.run(server.mcp.call_tool("judge_round", {"in_new_chat": True}))
assert "no check called" in reply("record_judgement", answers=[{"id": ["asked"], "answer": "yes"}])
real_time = engine.minutes_used
engine.minutes_used = lambda s: {}["secret words"]
told = reply("time_left")
engine.minutes_used = real_time
assert "KeyError" in told and "secret words" not in told

# a killed server takes along whatever the tests had started
if os.name != "nt":
    f = fresh()
    note = tmp / "grandchild"
    (f / "m.py").write_text(f"import subprocess, sys, time\np = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\nopen({str(note)!r}, 'w').write(str(p.pid))\ntime.sleep(120)\n")
    server_like = subprocess.Popen([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(ROOT)!r})\nfrom thita_mcp import engine\ns = engine.load(); engine.run_tests(s['folder'], engine.spec('tiny'), 1, False)"])
    while not (note.exists() and note.read_text()):
        time.sleep(.05)
    server_like.kill()
    server_like.wait()
    alive = lambda: subprocess.run(["ps", "-o", "stat=", "-p", note.read_text()], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")
    until = time.time() + 6
    while alive() and time.time() < until:
        time.sleep(.2)
    left = alive()
    if left:
        os.kill(int(note.read_text()), signal.SIGKILL)
    assert not left, "a process the tests started outlived the server"
    shutil.rmtree(tmp / "home/grading", ignore_errors=True)      # a killed server can't remove its copy. The next grading does, after an hour
    (tmp / "home/grading").mkdir()

# without uv, a round's Python that has gone missing is put back
if os.name != "nt":
    f = fresh()
    (f / "m.py").write_text(GOOD)
    python = f / ".venv/bin/python"
    for link in (f / ".venv/bin").glob("python*"):
        link.unlink()
        link.symlink_to(tmp / "no such python")
    real_which, shutil.which = shutil.which, lambda name: None
    try:
        assert points() == {"Add": 2, "Sub": 1}
    finally:
        shutil.which = real_which
    assert python.exists()

# nothing keeps running or stays on disk
code, out = watch.run([sys.executable, "-c", f"import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)']); open({str(tmp / 'pid')!r}, 'w').write(str(p.pid)); print('x' * 20_000_000); time.sleep(60)"], tmp, 20)
assert code and "printed too much" in out and len(out) < 5000
if os.name != "nt":
    time.sleep(.5)
    left = subprocess.run(["ps", "-o", "stat=", "-p", (tmp / "pid").read_text()], capture_output=True, text=True).stdout.strip()
    assert not left or left.startswith("Z"), left
assert not list((tmp / "home/grading").iterdir()) and not list((tmp / "home").glob("*.tmp"))
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD")
