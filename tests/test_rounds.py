"""Checks every round (or the ones named) against the shipping rules, through the engine. Usage: test_rounds.py [round ids]"""
import json
import os
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from thita_mcp import engine, review  # noqa: E402

os.environ.setdefault("THITA_HOME", tempfile.mkdtemp(prefix="thita-rounds-"))

NEED = {"id", "company", "title", "label", "kind", "minutes", "level", "parts", "runner", "real_round", "sources", "failing_at_start"}


def check(r):
    root, errs = engine.ROUNDS / r["id"], []
    bad = lambda ok, text: errs.append(text) if not ok else None
    bad(NEED <= set(r), f"round.json is missing {NEED - set(r)}")
    bad(r["level"] in engine.LEVELS and r["kind"] in ("debug", "build"), "level or kind")
    for n in range(1, r["parts"] + 1):
        bad((root / "parts" / str(n) / "brief.md").exists(), f"part {n} has no brief")
    text = " ".join(p.read_text(errors="replace") for d in ("repo", "parts") for p in (root / d).rglob("*") if p.is_file() and "hidden" not in p.parts and p.suffix in (".py", ".md"))
    bad(not re.search(r"\b(BUG|FIXME|XXX|planted|hidden test|solution)\b", text), "the learner's files give something away")
    budgets = [int(n) for p in (root / "parts").rglob("test_*.py") for n in re.findall(r"process_time\(\) - \w+ < (\d+)", p.read_text(encoding="utf-8"))]
    bad(r.get("seconds_per_test", 10) >= 1.5 * max(budgets, default=0), f"a test allows {max(budgets, default=0)} seconds of processor time, but is stopped before that")
    if r.get("review"):
        for i in r["review"]["issues"]:
            bad(i["severity"] in engine.SEVERITIES and len(i["why"].split()) > 8, f"issue {i['title']}")
            for p in [i, *i.get("also", [])]:
                f = root / "repo" / p["file"]
                bad(i.get("pr") or f.exists() and p["lines"][1] <= len(f.read_text().splitlines()), f"issue {i['title']} points outside {p['file']}")
        v = r["review"]["verdict"]
        numbered = [bool(i.get("pr")) for i in r["review"]["issues"]]
        bad(all(numbered) if isinstance(v, list) else not any(numbered), "number the pull request on every issue when there are several, and on none when there is one")
        ours = ", ".join(v) if isinstance(v, list) else v
        bad(sum(i["severity"] == "blocker" for i in r["review"]["issues"]) >= 1 and review.read_verdicts(r, ours) is not None, "review needs a blocker and a verdict")
    if not r["runner"]:
        return errs
    names = {t for a in r["areas"] for t in a["tests"]}
    ids = engine.expected(r, r["parts"], hidden=True)
    bad(names <= {x for i in ids for x in i.split(".")[-2:]}, f"areas name tests that don't exist: {names - {x for i in ids for x in i.split('.')[-2:]}}")
    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / "base"
        engine.overlay(root / "repo", base)
        engine.overlay(root / "parts/1/visible", base)
        engine.install(base, r)
        got = engine.run_tests(base, r, 1, hidden=False)
        want = engine.expected(r, 1, hidden=False)
        fails = sum(not got.get(i) for i in want)
        bad(fails == r["failing_at_start"], f"{fails} visible tests fail at the start, round.json says {r['failing_at_start']}")
        rows, ran = engine.score(base, r, r["parts"])
        open_areas = [x["area"] for x in rows if x["passed"] == x["total"] and x["area"] != "Still working as before"]
        bad(not open_areas, f"already passing before any work: {open_areas}")
        for kind in ("solution", "tempting"):
            work = Path(d) / kind
            shutil.copytree(base, work, symlinks=True)
            for n in range(2, r["parts"] + 1):
                engine.overlay(root / "parts" / str(n) / "visible", work)
            engine.overlay(root / kind, work)
            rows, ran = engine.score(work, r, r["parts"])
            full = [x["area"] for x in rows if x["passed"] == x["total"]]
            if kind == "solution":
                for again in range(2):
                    bad(len(full) == len(rows), f"our solution fails (run {again + 1}): {[x for x in rows if x['area'] not in full]}")
                    rows, ran = engine.score(work, r, r["parts"])
                    full = [x["area"] for x in rows if x["passed"] == x["total"]]
            else:
                vis = engine.run_tests(work, r, r["parts"], hidden=False)
                bad(all(vis.get(i) for i in engine.expected(r, r["parts"], hidden=False)), "the tempting answer should pass every visible test")
                bad(len(full) < len(rows), "the tempting answer passes the hidden tests too")
    return errs


rounds = [r for r in engine.all_rounds() if not sys.argv[1:] or r["id"] in sys.argv[1:]]
with ThreadPoolExecutor(4) as ex:
    results = list(ex.map(check, rounds))
for r, errs in zip(rounds, results):
    print(("ok    " if not errs else "FAIL  ") + r["id"] + "".join(f"\n      - {e}" for e in errs))
sys.exit(any(results) or not rounds)
