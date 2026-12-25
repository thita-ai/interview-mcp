"""Rounds: set up, clock, parts, tests, code reviews, scoring. Fixed rules only, and no model calls."""
import ast
import atexit
import base64
import contextlib
import difflib
import functools
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

from . import remote, review, watch
from . import folder as files
from .account import WEB as SITE
from .folder import RoundError, folder_of, home, overlay
from .levels import LEVELS
from .watch import run

HERE = Path(__file__).parent
ROUNDS = Path(os.environ.get("THITA_ROUNDS") or next(p for p in (HERE / "rounds", HERE.parent / "rounds") if p.exists()))
STATE_VERSION = 2
SEVERITIES = ("blocker", "major", "minor")
TEST_SETTINGS = ("pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "pyproject.toml", "tox.ini", "setup.cfg")


# ---- round files and saved state

_open = {}


def packed(round_id):
    return zipfile.ZipFile(io.BytesIO(base64.b85decode((ROUNDS / f"{round_id}.round").read_bytes())))


def root_of(round_id):
    """The round's files. In the installed package they are packed into one file, so nobody's AI reads an answer by accident."""
    if not (ROUNDS / f"{round_id}.round").exists():
        return next((p / round_id for p in (ROUNDS, *packs(), remote.place()) if (p / round_id / "round.json").exists()), ROUNDS / round_id)
    if round_id not in _open or not (_open[round_id] / "round.json").exists():
        place = home() / "unpacked"
        place.mkdir(parents=True, exist_ok=True)
        clear_old(place, 86400)                   # left behind when a server was killed
        d = Path(tempfile.mkdtemp(dir=place))
        atexit.register(shutil.rmtree, d, ignore_errors=True)
        packed(round_id).extractall(d)
        _open[round_id] = d
    return _open[round_id]


@functools.cache
def packed_spec(round_id):
    return json.loads(packed(round_id).read("round.json"))      # without unpacking twelve rounds to list them


def packs():
    """Folders of other people's rounds, in Thita's round format. The learner names them in THITA_PACKS."""
    return [p for x in os.environ.get("THITA_PACKS", "").split(os.pathsep) if x.strip() and (p := Path(x.strip()).expanduser()).is_dir()]


def all_rounds():
    """Ours, then other people's, then paid rounds that were opened here. The first one to use a name keeps it."""
    ids = sorted({p.stem for p in ROUNDS.glob("*.round")} | {p.parent.name for p in ROUNDS.glob("*/round.json")})
    rows = {i: packed_spec(i) if (ROUNDS / f"{i}.round").exists() else json.loads((ROUNDS / i / "round.json").read_text(encoding="utf-8")) for i in ids}
    for pack in packs():
        for f in sorted(pack.glob("*/round.json")):
            with contextlib.suppress(OSError, ValueError):
                rows.setdefault(f.parent.name, {**json.loads(f.read_text(encoding="utf-8")), "id": f.parent.name, "access": "free", "pack": pack.name})
    for x in remote.specs():
        rows.setdefault(x["id"], x)
    return list(rows.values())


def is_remote(r):
    return bool(r.get("remote_run"))


def clear_old(place, seconds):
    """Only for folders inside THITA_HOME that hold our own temporary copies."""
    for old in place.iterdir():
        with contextlib.suppress(OSError):
            if time.time() - old.stat().st_mtime > seconds and not old.is_symlink():
                shutil.rmtree(old, ignore_errors=True)


def spec(round_id):
    for r in all_rounds():
        if r["id"] == round_id:
            return r
    raise RoundError(f"There is no round called {str(round_id)[:60]}. Use list_rounds.")


def is_private(path):
    """Does this path lead to the hidden tests or the answers? Then nothing we say should name it."""
    p = Path(path).resolve()
    return any(p.is_relative_to(x.resolve()) for x in (ROUNDS, home() / "unpacked", home() / "grading"))


def state_file():
    return home() / "current.json"


@contextlib.contextmanager
def lock():
    """One change to the saved round at a time, across chats and editors."""
    home().mkdir(parents=True, exist_ok=True)
    with open(home() / "lock", "a+") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield


KEPT = {"attempt": int, "run": str, "round": str, "folder": str, "level": str, "levels_used": list, "started": (int, float), "part": int,
        "part_minutes": list, "theories": list, "findings": list, "submitted": (dict, type(None))}
RESULT = {"at": (int, float), "rows": list, "ran": bool, "verdict": str, "review": (dict, type(None)), "late": bool, "files": list, "lines": int,
          "tests_changed": bool, "protected_changed": list}


def readable(state):
    """Is this a saved round we can work with? Anything else would break a tool later, half-way through."""
    whole = lambda d, keys: isinstance(d, dict) and all(isinstance(d.get(k), t) for k, t in keys.items())
    return (whole(state, {"version": int, **KEPT}) and state["version"] == STATE_VERSION and {state["level"], *state["levels_used"]} <= set(LEVELS)
            and (state["submitted"] is None or whole(state["submitted"], RESULT)) and 1 <= state["part"] <= spec(state["round"])["parts"])


def load(set_aside=True):
    f = state_file()
    try:
        state = json.loads(f.read_text(encoding="utf-8"))
        if not readable(state):
            raise ValueError
        return state
    except FileNotFoundError:
        raise RoundError("No round is running. Use start_round.") from None
    except (ValueError, KeyError, TypeError, RecursionError, RoundError):
        if set_aside:
            with contextlib.suppress(OSError):
                f.replace(home() / f"unreadable-{int(time.time())}.json")
        raise RoundError("The saved round couldn't be read, so it was set aside. The learner's files are safe where they are. Start a new round with start_round.") from None


def save(state):
    home().mkdir(parents=True, exist_ok=True)
    new = home() / f"current-{uuid.uuid4().hex}.tmp"
    try:
        new.write_text(json.dumps(state, indent=1), encoding="utf-8")
        new.replace(state_file())
    finally:
        new.unlink(missing_ok=True)               # left over only when writing failed


def update(change, run_id=None):
    """Load, change and save the round in one step, so two chats can't overwrite each other."""
    with lock():
        state = load()
        if run_id and state["run"] != run_id:
            raise RoundError("Another round was started in the meantime.")
        result = change(state)
        save(state)
        return state, result


def forget():
    """Put the current round away. Nothing is deleted. If that can't be done, say so: carrying on would lose it."""
    if not state_file().exists():
        return
    history = home() / "history"
    try:
        history.mkdir(parents=True, exist_ok=True)
        state_file().replace(history / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}.json")
    except OSError as e:
        raise RoundError(f"Couldn't put the last round away in {history}: {e.strerror or 'it is not available'}. Nothing was changed. Fix that, then try again.") from None


def times_tried(round_id):
    tried = 0
    for f in (home() / "history").glob("*.json"):
        with contextlib.suppress(ValueError, OSError, KeyError, TypeError):
            tried += json.loads(f.read_text(encoding="utf-8"))["round"] == round_id
    return tried


def unmarked(state):
    """A code review that was handed in, but whose comments the AI hasn't matched yet."""
    return bool(state["submitted"] and state["submitted"]["verdict"] and not state["submitted"]["review"])


def minutes_used(state):
    return max(0, (state["submitted"] or {}).get("at", time.time()) - state["started"]) / 60


def brief(r, part):
    return (root_of(r["id"]) / "parts" / str(part) / "brief.md").read_text(encoding="utf-8").strip()


# ---- starting

def python_in(folder):
    return Path(folder) / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def install(folder, r, wrote=None, again=False):
    if not r.get("runner"):
        return
    folder, uv, req = Path(folder), shutil.which("uv"), Path(folder) / "requirements.txt"
    files.claim_venv(folder, wrote)
    want = (["-r", req] if req.exists() else []) + (["pytest>=8,<10"] if r["runner"] == "pytest" else [])
    if uv:
        steps = [[uv, "venv", "-q", "--no-config", "--no-project", "--allow-existing", "--python", sys.executable, ".venv"],
                 [uv, "pip", "install", "-q", "--no-config", *(["--reinstall"] if again else []), "--python", python_in(folder), *want]]
    else:
        for p in (folder / ".venv").glob("*/python*"):      # venv leaves a link to a Python that has gone, so it can't be run
            if p.is_symlink() and not p.exists() and not p.parent.is_symlink():
                p.unlink()
        steps = [[sys.executable, "-m", "venv", ".venv"], [python_in(folder), "-m", "pip", "install", "-q", "--disable-pip-version-check", *(["--force-reinstall"] if again else []), *want]]
    for cmd in steps:
        code, out = run(cmd, folder, 240)
        if code:
            raise RoundError("Couldn't install what this round needs. Check your internet connection and try again.\n" + out.strip()[-600:])


def test_command(r):
    py = r".venv\Scripts\python" if os.name == "nt" else ".venv/bin/python"
    return {"django": f"{py} manage.py test", "pytest": f"{py} -m pytest"}.get(r.get("runner"))


def start(round_id, folder, level=None):
    from . import catalog
    if level and level not in LEVELS:
        raise RoundError(f"Help level must be one of: {', '.join(LEVELS)}.")
    row = catalog.find(round_id) or spec(round_id)                # an unknown name is said before anything else

    def none_running():
        try:
            old = load()
        except RoundError:
            return
        if unmarked(old):
            raise RoundError(f"The last code review, {spec(old['round'])['title']}, still needs its comments marked. Call submit_round again to finish it, or quit_round to drop it.")
        if not old["submitted"] and files.is_ours(old["folder"], old["run"]):
            raise RoundError(f"A round is still running: {spec(old['round'])['title']}, in {old['folder']}. Use show_brief to see its task again. To start another one, submit it or use quit_round first.")
        if not old["submitted"]:
            raise RoundError(f"{spec(old['round'])['title']} is still running, but its folder isn't at {old['folder']} any more. If the learner moved it, use round_moved with the new place. If they're done with it, use quit_round, then start again.")

    none_running()
    if row.get("access") == "paid":
        files.check_folder(folder)                # before thita.ai counts it as one of today's rounds
        remote.open_round(round_id)
    r = spec(round_id)
    level = level or r["level"]
    wrote = {}
    try:
        dest = files.check_folder(folder)
        made = not dest.exists()
        dest.mkdir(parents=True, exist_ok=True)
        wrote[dest / files.SETUP] = files.write_new(dest, files.SETUP, str(os.getpid()))       # fails if another start got here first
    except FileExistsError:
        raise RoundError(files.BUSY) from None
    except OSError as e:
        raise RoundError(f"Can't use that folder: {e.strerror or 'it is not available'}. Pick another one.") from None
    try:
        root = root_of(round_id)
        files.lay([root / "repo", root / "parts" / "1" / "visible"], dest, {}, wrote)
        install(dest, r, wrote)
        if r.get("runner"):
            results = run_tests(dest, r, 1, hidden=False)
            failing = sum(not results.get(i) for i in expected(r, 1, hidden=False))
            if failing != r["failing_at_start"]:
                raise RoundError(f"The setup check failed ({failing} failing tests, not {r['failing_at_start']}), so the clock hasn't started. Nothing was left behind.")
        if not files.untouched(dest / files.SETUP, wrote):
            raise RoundError("The folder was moved or changed while it was being set up, so the clock hasn't started. Pick a new folder and leave it until the round starts.")
        run_id = uuid.uuid4().hex
        files.mark(dest, run_id)
        wrote[dest / files.MARK] = files.proof(dest / files.MARK)
        files.write_rules(dest, run_id, level, bool(r.get("review")), wrote)
        state = {"version": STATE_VERSION, "attempt": 1, "run": run_id, "round": round_id, "folder": str(dest), "level": level, "levels_used": [level],
                 "started": time.time(), "part": 1, "part_minutes": [], "theories": [], "findings": [], "submitted": None}
        with lock():
            none_running()
            forget()
            state["attempt"] = times_tried(round_id) + 1      # counted after the last round has joined the history
            save(state)
        (dest / files.SETUP).unlink(missing_ok=True)
    except BaseException as e:
        files.undo(dest, wrote, made)
        if isinstance(e, OSError):
            raise RoundError(f"Couldn't write to that folder: {e.strerror or 'it is not available'}. Pick another one.") from None
        raise
    return r, state


def given(r, part):
    """Every version of every file the learner was given so far: {name: {content, ...}}."""
    root, out = root_of(r["id"]), {}
    for src in [root / "repo", *(root / "parts" / str(n) / "visible" for n in range(1, part + 1))]:
        for name, p in files.files_in(src).items():
            out.setdefault(name, set()).add(p.read_bytes())
    return out


# ---- tests

def expected(r, part, hidden, only=False):
    """Every test up to this part, read from our own files, so a crash can't shrink the total."""
    root, found = root_of(r["id"]) / "parts", []
    for n in ([part] if only else range(1, part + 1)):
        for kind in ("visible", "hidden") if hidden else ("visible",):
            for f in sorted((root / str(n) / kind).glob("tests/**/test_*.py")):
                module = ".".join(f.relative_to(root / str(n) / kind).with_suffix("").parts)
                for node in ast.parse(f.read_text(encoding="utf-8")).body:
                    if isinstance(node, ast.ClassDef):
                        found += [f"{module}.{node.name}.{x.name}" for x in node.body
                                  if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name.startswith("test")]
                    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                        found.append(f"{module}.{node.name}")
    return found


def has_what_tests_need(folder, r):
    return not run([python_in(folder), "-I", "-c", f"import {r['runner']}"], folder, 60)[0]


def run_tests(folder, r, part, hidden):
    """Returns {test: passed}, or nothing if the learner's code can't start. A rebuilt or emptied .venv is put right first, not blamed on the code."""
    got = grade(folder, r, part, hidden)
    if not got and r.get("runner") and Path(folder).is_dir() and not has_what_tests_need(folder, r):
        install(folder, r, again=True)
        got = grade(folder, r, part, hidden)
    return got


def grade(folder, r, part, hidden):
    """Run on a copy, with our own copy of the tests, so edits to the tests change nothing. Returns {test: passed}."""
    if not r.get("runner"):
        return {}
    root, temp = root_of(r["id"]), home() / "grading"
    temp.mkdir(parents=True, exist_ok=True)
    clear_old(temp, 3600)                         # left behind if the server was killed while grading
    if not python_in(folder).exists():
        install(folder, r)
    with tempfile.TemporaryDirectory(dir=temp, ignore_cleanup_errors=True) as d:
        work = Path(d) / "work"
        files.copy_to_grade(folder, work)
        tests = work / "tests"
        if tests.is_symlink() or tests.is_file():
            tests.unlink()
        shutil.rmtree(tests, ignore_errors=True)
        for name in ("conftest.py", *TEST_SETTINGS):                                       # could change which tests run, or how they're named
            if (work / name).is_symlink() or (work / name).is_file():
                (work / name).unlink()
            if (root / "repo" / name).exists():
                shutil.copyfile(root / "repo" / name, work / name)
        overlay(root / "repo" / "tests", tests)
        for n in range(1, part + 1):
            for kind in ("visible", "hidden") if hidden else ("visible",):
                overlay(root / "parts" / str(n) / kind, work)
        with tempfile.TemporaryDirectory(dir=d) as keep:
            for name in r.get("protected", []):
                (Path(keep) / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / "repo" / name, Path(keep) / name)
            overlay(Path(keep), work)
        name = {"django": "django_runner", "pytest": "pytest_runner"}[r["runner"]]
        (work / "thita_runner.py").unlink(missing_ok=True)
        shutil.copyfile(HERE / f"{name}.py", work / "thita_runner.py")
        cmd = (["manage.py", "test", "tests", "--testrunner", "thita_runner.Runner"] if r["runner"] == "django" else
               ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "thita_runner", "tests"])
        return watch.run_tests([python_in(folder), *cmd], work, r.get("seconds_per_test", 10), r.get("test_seconds", 90), {})


def areas_of(r, part=None):
    return [a for a in r.get("areas", []) if part is None or a["part"] == part]


def score(folder, r, part):
    """Rows for every area. Parts never reached count as nothing passed."""
    results = run_tests(folder, r, part, hidden=True)
    ids = expected(r, r["parts"], hidden=True) if r.get("runner") else []
    rows, used = [], set()
    for a in areas_of(r):
        mine = [i for i in ids if set(i.split(".")[-2:]) & set(a["tests"])]
        used |= set(mine)
        rows.append({"area": a["name"], "part": a["part"], "passed": sum(results.get(i, False) for i in mine), "total": len(mine)})
    if rest := [i for i in ids if i not in used]:
        rows.append({"area": "Still working as before", "part": 1, "passed": sum(results.get(i, False) for i in rest), "total": len(rest)})
    return rows, bool(results) or not r.get("runner")


def next_part():
    """Test the current part. Opens the next one when everything so far passes. Returns (round, rows, brief or None, state)."""
    state = load()
    r, part = spec(state["round"]), state["part"]
    if state["submitted"]:
        raise RoundError("The round is over.")
    if r["parts"] == 1:
        raise RoundError("This round has one part. Use submit_round when the learner is done.")
    if part == r["parts"]:
        raise RoundError("This is the last part. Use submit_round when the learner is done.")
    folder = folder_of(state)
    rows, ran = remote.check(folder, r, part, given(r, part)) if is_remote(r) else score(folder, r, part)
    folder_of(state)                              # the tests took a while, and the folder may have moved
    if not ran:
        raise RoundError(f"The code doesn't start, so part {part} can't be checked. The learner can run the tests to see the error.")
    now = [x for x in rows if x["part"] <= part]
    if any(x["passed"] < x["total"] for x in now):
        return r, now, None, state

    def change(s):
        if s["submitted"] or s["part"] != part:
            raise RoundError("The round moved on in another chat.")
        s["part_minutes"].append(int(minutes_used(s)))
        s["part"] = part + 1

    files.lay([root_of(r["id"]) / "parts" / str(part + 1) / "visible"], folder, given(r, part), still_ours=lambda: folder_of(state))
    state, _ = update(change, state["run"])
    return r, now, brief(r, part + 1), state


# ---- code reviews

def log_finding(file, line, comment, severity, pr=0):
    if severity not in SEVERITIES:
        raise RoundError(f"Severity must be one of: {', '.join(SEVERITIES)}.")
    if not file.strip():
        raise RoundError("Say which file this is about.")
    if len(comment.split()) < 4:
        raise RoundError("Say what is wrong and why it matters, in the learner's words.")

    def change(state):
        if state["submitted"]:
            raise RoundError("The round is over.")
        rev = spec(state["round"]).get("review")
        if not rev:
            raise RoundError("This round isn't a code review. For an idea about what is wrong, use log_theory.")
        many = sorted({i["pr"] for i in rev["issues"] if i.get("pr")})
        if many and not 1 <= pr <= len(rev["verdict"] if isinstance(rev["verdict"], list) else many):
            raise RoundError("Say which pull request this is about, by its number.")
        if len(state["findings"]) >= 60:
            raise RoundError("That's 60 findings. Keep the ones that matter.")
        name = " ".join(file.split()).replace("\\", "/").removeprefix(state["folder"].replace("\\", "/")).lstrip("/").removeprefix("./")
        state["findings"].append({"pr": pr if many else 0, "file": name[:300], "line": line, "comment": comment[:1500], "severity": severity})
        return len(state["findings"])

    return update(change)


def mark(marks):
    """Second half of a code review: take the AI's reading of each comment and work out the result."""
    def change(state):
        if not (state["submitted"] or {}).get("verdict"):
            raise RoundError("There is no code review waiting to be marked.")
        if state["submitted"]["review"]:
            return
        r = spec(state["round"])
        try:
            read = review.read_marks(state, r, marks)
        except ValueError as e:
            raise RoundError(str(e)) from None
        state["submitted"]["review"] = review.score(state, r, state["submitted"]["verdict"], read)
    return update(change)[0]


# ---- finishing

def python_files(base):
    return {n: p for n, p in files.files_in(base).items() if n.endswith(".py") and p.is_file() and p.stat().st_size < 2_000_000}


def changes(folder, r, part=1):
    """What the learner changed, compared with the code they were given."""
    root = root_of(r["id"])
    given = python_files(root / "repo")
    for n in range(1, part + 1):
        if (root / "parts" / str(n) / "visible").exists():
            given |= python_files(root / "parts" / str(n) / "visible")
    now, lines, changed, tests, diff = python_files(folder), 0, [], False, []
    for n in sorted(set(given) | set(now)):
        a, b = [x[n].read_text(encoding="utf-8", errors="replace").splitlines() if n in x else [] for x in (given, now)]
        if a == b:
            continue
        if n.startswith("tests/"):
            tests = tests or bool(a)              # writing new tests is fine
            continue
        changed.append(n)
        step = list(difflib.unified_diff(a, b, n, n, lineterm="", n=1))
        lines += sum(x[0] in "+-" for x in step[2:])
        diff += step
    same = lambda n: (Path(folder) / n).is_file() and (Path(folder) / n).read_bytes() == (root / "repo" / n).read_bytes()
    return {"files": changed, "lines": lines, "tests_changed": tests, "protected_changed": [n for n in r.get("protected", []) if not same(n)],
            "diff": "\n".join(diff)[:12000]}


def starts_empty(r):
    """True if every visible test fails until the learner has written something."""
    return bool(r.get("runner")) and r["failing_at_start"] == len(expected(r, 1, hidden=False))


def nothing_yet(folder, r, part):
    return part == 1 and starts_empty(r) and not changes(folder, r)["files"]


def summary(state, r, changed, at):
    """What a paid round's result page needs besides the test results."""
    used = max(0, at - state["started"]) / 60
    return {"minutes": int(used), "late": used > r["minutes"], "help": state["levels_used"], "attempt": state.get("attempt", 1), "lines": changed["lines"],
            "changed_files": len(changed["files"]), "theories": [len(state["theories"]), sum(t["before_first_edit"] for t in state["theories"])],
            "message": state.get("message")}


def submit(verdict="", anyway=False, no_message=False):
    """Score the round, once. Asking again gives the same result back, so a lost reply loses nothing."""
    at, state = time.time(), load()
    r = spec(state["round"])
    if state["submitted"]:
        files.remove_rules(state["folder"], state["run"])      # in case the server stopped before doing it
        return r, state
    if r.get("review") and review.read_verdicts(r, verdict) is None:
        many = isinstance(r["review"]["verdict"], list)
        raise RoundError(f"This is a code review, so ask the learner for a verdict first: {' or '.join(review.VERDICTS)}"
                         + (f", for each of the {len(r['review']['verdict'])} pull requests in order, separated by commas." if many else "."))
    if r.get("explain") and not state.get("message") and not no_message:
        from . import explain
        raise RoundError(f"{explain.ask(r)} Say this to the learner word for word, then pass their message to message_customer. The submission hasn't been used. "
                         "If they'd rather skip it, use submit_round with no_message set to true.")
    folder, link, extra = folder_of(state), "", {}
    if is_remote(r):                              # the site scores it once, so find out first whether it runs at all
        ran = bool(run_tests(folder, r, state["part"], hidden=False))
        rows = []
    else:
        rows, ran = score(folder, r, state["part"])
    folder_of(state)                              # the tests took a while, and the folder may have moved
    if not ran and not anyway and nothing_yet(folder, r, state["part"]):
        raise RoundError("There's no code to test yet, because nothing has been written since the start. The submission hasn't been used. "
                         "To hand in nothing, use submit_round with anyway set to true.")
    if not ran and not anyway:
        raise RoundError("The code doesn't start, so every test would fail. The submission hasn't been used. The learner can run the tests to see the error, "
                         "or submit anyway (submit_round with anyway set to true).")
    changed = changes(folder, r, state["part"])
    if is_remote(r):
        now = load()                              # the local tests took a while. Another chat may have moved on
        if now["run"] != state["run"] or now["submitted"] or now["part"] != state["part"]:
            raise RoundError("The round moved on in another chat while the tests ran. Nothing was submitted. Call submit_round again.")
        rows, ran, link, must = remote.submit(folder, r, state["part"], summary(state, r, changed, at), given(r, state["part"]))
        extra = {"link": link, "must": must}

    def finish(s):
        if s["submitted"]:
            return
        if s["part"] != state["part"]:
            raise RoundError("The next part opened in another chat while the tests ran. Nothing was submitted. Call submit_round again.")
        s["submitted"] = {"at": at, "rows": rows, "ran": ran, "verdict": verdict if r.get("review") else "",
                          "review": review.score(s, r, verdict, {}) if r.get("review") and not s["findings"] else None,
                          "late": (at - s["started"]) / 60 > r["minutes"], **changed}
        s.update(extra)

    state, _ = update(finish, state["run"])
    files.remove_rules(folder, state["run"])
    return r, state


def result_link(state):
    """The full result on Thita. Everything sits after the #, which browsers never send to a server. Never includes code."""
    if state.get("link"):
        return state["link"]
    s, r = state["submitted"], spec(state["round"])
    data = {"v": 1, "id": r["id"], "rv": r.get("version", 1), "try": state.get("attempt", 1), "ran": s["ran"], "m": int(minutes_used(state)), "late": s["late"], "help": state["levels_used"],
            "part": state["part"], "areas": [[x["passed"], x["total"]] for x in s["rows"]], "lines": s["lines"], "files": len(s["files"]),
            "theories": [len(state["theories"]), sum(t["before_first_edit"] for t in state["theories"])]}
    if s["review"]:
        data["review"] = {"found": [int(x["found"]) for x in s["review"]["issues"]], "comments": len(s["review"]["comments"]),
                          "other": sum(not c["issues"] for c in s["review"]["comments"]), "verdicts": [int(v) for v in s["review"]["right_verdicts"]]}
    if j := state.get("judged"):
        data["judge"] = {"score": j["score"], "groups": [[g["group"], g["earned"], g["points"]] for g in j["groups"]]}
    if state.get("covered") is not None:
        data |= {"v": 2, "explain": [int(c["covered"]) for c in state["covered"]]}
    packed = base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")
    return f"{SITE}/result#{packed}"
