"""The learner's folder. Four rules, each there because a tester lost a file without it:
1. Write only in a folder that carries this round's mark.
2. Never write or delete through a link.
3. Never replace a file unless what's in it is exactly what Thita gave them.
4. Never clean up after a crash. If a start was cut off, ask for another folder."""
import contextlib
import os
import shutil
import stat
import time
import uuid
from pathlib import Path

from .levels import LEVELS, rules

MARK, SETUP = ".thita-round", ".thita-setup"
SKIP_NAMES = {"__pycache__", ".git", ".hg", ".pytest_cache", ".DS_Store", "node_modules", ".tox", ".nox", MARK, SETUP}
FINE_IN_A_NEW_FOLDER = {".git", ".DS_Store", ".vscode", ".idea", ".claude", ".cursor"}
WRITTEN_BY_US = "<!-- Written by Thita for this round. -->\n"
VENV, OUR_VENV = ".venv", "made-by-thita"
MOST_BYTES, MOST_FILES = 200_000_000, 20_000
LONGEST_SETUP = 600


def home():
    """Where Thita keeps its own files."""
    return Path(os.environ.get("THITA_HOME", Path.home() / ".thita"))


class RoundError(Exception):
    """Something the learner should be told, in plain words."""


def skip(folder, names):
    """Leaves out virtual environments, caches, and anything that isn't an ordinary file, folder or link."""
    out = set()
    for n in names:
        p = Path(folder, n)
        try:
            mode = p.lstat().st_mode
        except OSError:
            out.add(n)
            continue
        try:
            python = (p / "pyvenv.cfg").exists()
        except OSError:
            python = False                        # a folder we may not look into. Copying it will say so, by name
        ordinary = stat.S_ISREG(mode) or stat.S_ISDIR(mode) or stat.S_ISLNK(mode)
        if n in SKIP_NAMES or n.endswith((".pyc", ".sqlite3")) or not ordinary or python:
            out.add(n)
    return out


def files_in(base):
    """Every file under a folder, as {relative path: path}, without the skipped ones."""
    found = {}
    for folder, dirs, files in os.walk(base):
        gone = skip(folder, dirs + files)
        dirs[:] = [d for d in dirs if d not in gone]
        found |= {Path(folder, f).relative_to(base).as_posix(): Path(folder, f) for f in files if f not in gone}
        if len(found) > MOST_FILES:
            break
    return found


def overlay(src, dest):
    """For our own temporary copies only. Lays files over a folder and replaces whatever is in the way."""
    if not src.exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    for p in sorted(src.iterdir()):
        if skip(src, [p.name]):
            continue
        to = dest / p.name
        if to.is_symlink() or (to.exists() and to.is_dir() != p.is_dir()):
            shutil.rmtree(to) if to.is_dir() and not to.is_symlink() else to.unlink()
        overlay(p, to) if p.is_dir() else shutil.copyfile(p, to)


def copy_to_grade(folder, work):
    """A copy to run the tests on. Refuses a folder that has grown far beyond a round, before copying anything."""
    size = 0
    files = files_in(folder)
    for p in files.values():
        with contextlib.suppress(OSError):
            size += p.lstat().st_size
    if size > MOST_BYTES or len(files) > MOST_FILES:
        raise RoundError("The round's folder has become too big to test. Move large files or other projects out of it and try again. Nothing was submitted.")
    shutil.copytree(folder, work, ignore=skip, symlinks=True)


# ---- whose folder is it

def mark(folder, run_id):
    write_new(folder, MARK, run_id + "\n")


def is_ours(folder, run_id):
    p = Path(folder) / MARK
    try:
        return not p.is_symlink() and p.read_text(encoding="utf-8").strip() == run_id
    except (OSError, ValueError):
        return False


def folder_of(state):
    f = Path(state["folder"])
    if not f.is_dir():
        raise RoundError(f"The round's folder isn't at {f} any more. Move it back, or use round_moved with the new place. Nothing was submitted.")
    if not is_ours(f, state["run"]):
        raise RoundError(f"The folder at {f} isn't this round's folder any more, so nothing in it was touched. Use round_moved with the right place, or quit_round.")
    return f


def path_from(text):
    """A path typed by somebody. Some text can't be one at all, and Python says so in its own words."""
    try:
        if "\0" in text:
            raise ValueError
        return Path(text).expanduser()
    except (ValueError, RuntimeError):
        raise RoundError("This computer can't read that as a folder. Give the folder as an absolute path.") from None


def moved_to(folder, run_id, given):
    """`given` are the names of the files the round came with. A stray copy of our mark isn't enough."""
    new = path_from(folder)
    if not new.is_absolute() or not new.is_dir():
        raise RoundError("Give the absolute path of the folder's new place.")
    if not is_ours(new, run_id) or sum((new / n).is_file() for n in given) * 2 < len(given):
        raise RoundError("That isn't this round's folder, so nothing changed. Give the folder that holds the round's README and code.")
    return str(new)


# ---- writing

def clear_way(folder, name):
    """True if every folder on the way to this file is a real one, so nothing is written through a link."""
    at = Path(folder)
    for part in Path(name).parts[:-1]:
        at = at / part
        if at.is_symlink() or (at.exists() and not at.is_dir()):
            return False
    return True


def holds(p, allowed):
    """True if p is an ordinary file whose content is one of ours."""
    try:
        return not p.is_symlink() and p.is_file() and p.read_bytes() in allowed
    except OSError:
        return False


def put(folder, name, data):
    """Write one file. The new version takes the old one's place in one step, so a link swapped in meanwhile isn't followed.
    Never creates the round's folder itself, so one that was moved away doesn't come back half-empty."""
    to = Path(folder) / name
    new = to.with_name(f".thita-{uuid.uuid4().hex}")
    try:
        for part in reversed(Path(name).parents[:-1]):
            (Path(folder) / part).mkdir(exist_ok=True)
        with open(new, "xb") as f:
            f.write(data)
        new.replace(to)
    except OSError as e:
        raise RoundError(f"Couldn't write {name} in {folder}: {e.strerror or 'it is not available'}. Your own files weren't touched. Check that you can write there, then try again.") from None
    finally:
        with contextlib.suppress(OSError):
            new.unlink(missing_ok=True)
    return proof(to)


def write_new(folder, name, text):
    """Create a file, or fail if anything has that name."""
    with open(Path(folder) / name, "x", encoding="utf-8") as f:
        f.write(text)
    return proof(Path(folder) / name)


def lay(sources, folder, known, wrote=None, still_ours=lambda: None):
    """Give the learner files. `known` maps a name to every version Thita has given. Checks everything before writing anything.
    A file that already holds the new version is fine: a server that stopped half-way left it. `wrote` collects {path: proof} as it goes."""
    want = {name: p.read_bytes() for src in sources for name, p in files_in(src).items()}
    wrote = {} if wrote is None else wrote
    in_the_way = [n for n, data in want.items() if not clear_way(folder, n)
                  or (os.path.lexists(Path(folder) / n) and not holds(Path(folder) / n, {data, *known.get(n, ())}))]
    if in_the_way:
        raise RoundError(f"The next files include {', '.join(sorted(in_the_way)[:3])}, and you already have your own version there. "
                         "Nothing was changed. Rename or move yours, then try again.")
    for n, data in want.items():
        still_ours()
        if not holds(Path(folder) / n, (data,)):
            wrote[Path(folder) / n] = put(folder, n, data)
    return wrote


def save_result(folder, text):
    """Never replaces anything: takes the next free name. Returns the name used, or None."""
    data = text.encode("utf-8")
    for n in range(1, 50):
        name = "thita-result.txt" if n == 1 else f"thita-result-{n}.txt"
        if holds(Path(folder) / name, (data,)):
            return name
        if not os.path.lexists(Path(folder) / name):
            put(folder, name, data)
            return name
    return None


# ---- the rules for the learner's AI

def rule_files(level=None, review=False):
    """Every text we could have written. Anything else was edited by the learner, so it stays."""
    agents = [(WRITTEN_BY_US + rules(x, y)).encode() for x in ([level] if level else LEVELS) for y in ([review] if level else (False, True))]
    return {"AGENTS.md": agents, "CLAUDE.md": [b"@AGENTS.md\n"]}


def write_rules(folder, run_id, level, review=False, wrote=None):
    for name, (text, *_) in rule_files(level, review).items():
        p = Path(folder) / name
        if is_ours(folder, run_id) and (not os.path.lexists(p) or holds(p, rule_files()[name])):
            proved = put(folder, name, text)
            if wrote is not None:
                wrote[p] = proved


def remove_rules(folder, run_id):
    """Checks the mark for each file: tests may have run for a minute since the last look, and another project can sit here now."""
    for name, texts in rule_files().items():
        with contextlib.suppress(OSError):
            if is_ours(folder, run_id) and holds(Path(folder) / name, texts):
                (Path(folder) / name).unlink()


# ---- the round's own Python

def claim_venv(folder, wrote=None):
    """Make sure .venv is a real folder that we made, so installing can't write into somebody else's."""
    venv = Path(folder) / VENV
    if os.path.lexists(venv):
        if venv.is_symlink() or not (venv / OUR_VENV).is_file():
            raise RoundError("There's a .venv in the round's folder that Thita didn't make, so nothing was done. Move or delete that .venv and try again. Thita makes its own.")
        return
    venv.mkdir()
    made = write_new(venv, OUR_VENV, "")
    if wrote is not None:
        wrote[venv / OUR_VENV] = made


# ---- setting up, and undoing it

def proof(p):
    s = p.lstat()
    return s.st_ino, s.st_mtime_ns, s.st_size


def untouched(p, wrote):
    try:
        return p in wrote and proof(p) == wrote[p]
    except OSError:
        return False


def undo(dest, wrote, made_folder):
    """Undo a start that failed just now. `wrote` holds {path: proof}, so a file touched since then stays, and so does a .venv we didn't make."""
    if not (dest / VENV).is_symlink() and untouched(dest / VENV / OUR_VENV, wrote):
        shutil.rmtree(dest / VENV, ignore_errors=True)
    for p in wrote:
        with contextlib.suppress(OSError):
            if untouched(p, wrote):
                p.unlink()
    for folder in sorted({x for p in wrote for x in p.parents if dest in x.parents}, key=lambda x: -len(x.parts)):
        with contextlib.suppress(OSError):
            folder.rmdir()                                      # only succeeds when it is empty
    if made_folder:
        with contextlib.suppress(OSError):
            dest.rmdir()


def setting_up(folder):
    """Is another start still working in this folder? It leaves its process number there."""
    f = Path(folder) / SETUP
    try:
        pid, age = int(f.read_text(encoding="utf-8")), time.time() - f.stat().st_mtime
        if age > LONGEST_SETUP:
            return False
        if os.name != "nt":                       # on Windows, asking like this would stop the process
            os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError, OverflowError):
        return False


BUSY = "A start is still setting up in that folder. Wait a minute, then use list_rounds: the round shows there once it's ready."


def check_folder(folder):
    dest = path_from(folder)
    if not dest.is_absolute():
        raise RoundError("Give the folder as an absolute path.")
    if os.pathsep in str(dest) and os.name != "nt":
        raise RoundError(f"Pick a folder without \"{os.pathsep}\" in its path. Python can't set up there.")
    if set("[]") & set(str(dest)):
        raise RoundError("Pick a folder without [ or ] in its path. The tests can't be run from the terminal there.")
    if dest.exists() and not dest.is_dir():
        raise RoundError("That's a file, not a folder. Pick a new folder.")
    inside = {p.name for p in dest.iterdir()} if dest.exists() else set()
    if SETUP in inside and setting_up(dest):
        raise RoundError(BUSY)
    if SETUP in inside:
        raise RoundError("An earlier start was cut off in that folder, so it's half-made. Pick a new folder. You can delete the old one if nothing in it is yours.")
    if inside - FINE_IN_A_NEW_FOLDER:
        raise RoundError("That folder isn't empty. Pick a new one so nothing gets overwritten.")
    return dest
