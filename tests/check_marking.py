"""Has a real agent mark labelled review comments. Usage: check_marking.py [model] [round]"""
import json
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from thita_mcp import review  # noqa: E402

model, only = (sys.argv[1:] + ["sonnet"])[0], (sys.argv[2:] + [""])[0]
SIZE = 12  # about as many comments as a real review has


def ask(job):
    name, r, rows = job
    issues = r["review"]["issues"]
    # A comment sits in the pull request, and at the place, of the problem it was written about.
    at = [issues[row["issue"] or 0] for row in rows]
    state = {"findings": [{"file": i["file"], "line": i["lines"][0], "pr": i.get("pr", 0), "comment": row["comment"]} for i, row in zip(at, rows)]}
    prompt = review.task(state, r) + "\n\nHere there's no tool to call: answer with only the JSON list you would have passed to mark_findings."
    with tempfile.TemporaryDirectory() as d:
        said = subprocess.run(["claude", "-p", "--model", model, "--strict-mcp-config", "--setting-sources", "project", "--tools", ""], input=prompt,
                              cwd=d, capture_output=True, text=True, timeout=170).stdout
    try:
        marks = review.read_marks(state, r, json.loads(re.search(r"\[.*\]", said, re.S)[0]))
    except (TypeError, ValueError) as e:
        return [(name, row, None, f"{e}: {said[-200:]}") for row in rows]
    return [(name, row, *marks[n]) for n, row in enumerate(rows)]


jobs = []
for f in sorted((ROOT / "tests/marking").glob(f"{only}*.json")):
    rows, r = json.loads(f.read_text()), json.loads((ROOT / "rounds" / f.stem / "round.json").read_text())
    random.Random(7).shuffle(rows)
    jobs += [(f.stem, r, rows[n:n + SIZE]) for n in range(0, len(rows), SIZE)]
tally, wrong = Counter(), []
with ThreadPoolExecutor(10) as ex:
    for name, row, yes, no in (x for part in ex.map(ask, jobs) for x in part):
        want, i = row["want"], row["issue"]
        good = yes is not None and {"describes": i in yes, "not": i not in yes, "denies": i not in yes, "nothing": not yes}[want]
        tally[want, good] += 1
        if not good:
            wrong.append(f"{name} {want} {i} got {yes} {no}: {row['comment']}")
print("\n".join(wrong))
share = {w: tally[w, True] / max(1, tally[w, True] + tally[w, False]) for w in ("describes", "not", "denies", "nothing")}
print(model, {w: f"{tally[w, True]} of {tally[w, True] + tally[w, False]}" for w in share})
sys.exit(not (share["describes"] >= .95 and share["not"] >= .9 and share["denies"] == share["nothing"] == 1))
