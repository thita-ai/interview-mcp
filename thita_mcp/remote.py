"""Paid rounds. The code and the tests you can see come here. The hidden tests, causes and fixes stay on thita.ai, which also does the scoring."""
import json
import re
import shutil
from pathlib import Path, PurePosixPath

from . import account
from . import folder as files
from .folder import RoundError

MOST_FILES, MOST_BYTES = 30, 1_000_000
TEXT = {".py", ".md", ".txt", ".csv", ".json", ".toml", ".cfg", ".ini"}


def place():
    return files.home() / "paid"


def safe(name):
    """A path from the site, only if it stays inside the folder it is meant for."""
    p = PurePosixPath(str(name))
    if not re.fullmatch(r"[A-Za-z0-9_./-]{1,200}", str(name)) or p.is_absolute() or ".." in p.parts or p.parts[0].startswith(".") or not p.parts:
        raise RoundError("thita.ai sent a file this tool won't write, so the round wasn't set up.")
    return Path(*p.parts)


def lay(rows, dest):
    if len(rows) > 200:
        raise RoundError("thita.ai sent more files than a round has, so nothing was set up.")
    for f in rows:
        to = dest / safe(f["path"])
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_text(f["text"], encoding="utf-8")


UNSURE = ("thita.ai didn't answer in time. If you were submitting, it may already be handed in: submit again before you change anything, and you'll get that result. "
          "If you were checking a part, look for a loop that never ends, then try again. Your files are safe.")


def said_no(e, round_id=""):
    if e.status == 409 and e.code == "wrong_part":
        return RoundError("thita.ai already opened the next part, but its reply was lost on the way. Say \"next part\" to get it, then carry on. Nothing was submitted.")
    if e.status == 409:
        return RoundError(str(e.body.get("message") or "thita.ai can't do that right now.")[:300])
    if e.status in (500, 502, 504):
        return RoundError(UNSURE)
    if e.status == 401:
        return RoundError("You're signed out of thita.ai. Your files are safe. Say \"connect Thita\" to sign in again, then carry on. For the assistant: call unlock.")
    if e.status == 403:
        return RoundError(f"This round needs a paid plan. Unlock it here: {account.WEB}/unlock?round={round_id}")
    if e.status == 429:
        return RoundError(str(e.body.get("message") or "That's a lot of checks in a short time. Wait a few minutes, then try again.")[:300])
    if e.status == 503:
        return RoundError("thita.ai can't run tests right now. Your code is safe. Try again in a few minutes.")
    return RoundError(f"thita.ai couldn't do that: {str(e)[:200]}")


def ask(path, body, round_id="", seconds=180):
    try:
        return account.call(path, body, seconds=seconds)[1]
    except account.Refused as e:
        raise said_no(e, round_id) from None
    except account.NoAnswer:
        raise RoundError(UNSURE) from None


def open_round(round_id):
    """Fetch a paid round's starting files. Kept in Thita's own folder, in the same shape as a free one."""
    got = ask(f"/rounds/{round_id}/open", {}, round_id)
    root = place() / round_id
    shutil.rmtree(root, ignore_errors=True)
    lay(got["files"], root)
    spec = {**got["spec"], "id": round_id, "access": "paid", "remote_run": got["run_id"]}
    for a in spec.get("areas", []):
        a.setdefault("tests", [])
    (root / "round.json").write_text(json.dumps(spec), encoding="utf-8")
    return root


def specs():
    out = []
    for f in sorted(place().glob("*/round.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def upload(folder, given):
    """What scoring needs and nothing else: the round's own files, and Python files the learner added. Notes and anything else stay here."""
    rows, size = [], 0
    for name, p in sorted(files.files_in(folder).items()):
        hidden = any(part.startswith(".") for part in PurePosixPath(name).parts)      # settings folders can hold private things
        if hidden or (name not in given and p.suffix != ".py") or p.suffix not in TEXT or p.is_symlink() or name in ("AGENTS.md", "CLAUDE.md", "thita-result.txt"):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        size += len(text.encode())
        rows.append({"path": name, "text": text})
    if len(rows) > MOST_FILES or size > MOST_BYTES:
        raise RoundError(f"The round's folder is too big to send: {len(rows)} files, {size // 1000} KB. Move anything that isn't part of the round out of it. Nothing was submitted.")
    return rows


def rows_of(got, r):
    names = [(a["name"], a["part"]) for a in r["areas"]]
    rows = [{"area": str(x["name"]), "part": int(x["part"]), "passed": int(x["passed"]), "total": int(x["total"])} for x in got["areas"]]
    if [(x["area"], x["part"]) for x in rows if x["area"] != "Still working as before"] != names:
        raise RoundError("thita.ai's answer doesn't match this round. Update the tool, then try again. Nothing was submitted.")
    return rows


def check(folder, r, part, given):
    """Returns (rows, ran). When the part passes, the next one is laid out beside the first."""
    got = ask(f"/runs/{r['remote_run']}/check", {"part": part, "files": upload(folder, given)}, r["id"])
    if nxt := got.get("next"):
        at = place() / r["id"] / "parts" / str(part + 1)
        lay(nxt["files"], at / "visible")
        at.mkdir(parents=True, exist_ok=True)
        (at / "brief.md").write_text(nxt["brief"], encoding="utf-8")
    return rows_of(got, r), bool(got["ran"])


def submit(folder, r, part, summary, given):
    got = ask(f"/runs/{r['remote_run']}/submit", {"part": part, "files": upload(folder, given), "summary": summary}, r["id"])
    link = str(got.get("result_url", ""))
    return rows_of(got, r), bool(got["ran"]), link if link.startswith(account.OWN) else "", got.get("explain")


def marks(r, rows):
    ask(f"/runs/{r['remote_run']}/explain", {"marks": rows}, r["id"])
