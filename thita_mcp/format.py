"""Checks a round folder against the round format (FORMAT.md): the file first, then the round itself, by running it."""
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from . import engine, review

SCHEMA = json.loads((Path(__file__).parent / "round.schema.json").read_text(encoding="utf-8"))
KINDS = {"object": dict, "array": list, "string": str, "integer": int}


def against(value, schema, at="round.json"):
    """The few parts of JSON Schema our file uses, in words an author can act on."""
    if "const" in schema and value != schema["const"]:
        return [f"{at} must be {schema['const']}"]
    if "enum" in schema:
        return [] if value in schema["enum"] else [f"{at} must be one of: {', '.join(str(x) for x in schema['enum'])}"]
    if (kind := schema.get("type")) and (not isinstance(value, KINDS[kind]) or isinstance(value, bool)):
        return [f"{at} must be {'an' if kind[0] in 'aio' else 'a'} {kind}"]
    out = []
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            out.append(f"{at} has the wrong form: {value[:60]!r}")
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10**9):
            out.append(f"{at} should be {schema.get('minLength', 0)} to {schema.get('maxLength', 'any number of')} characters")
    elif isinstance(value, int) and not schema.get("minimum", value) <= value <= schema.get("maximum", value):
        out.append(f"{at} is out of range")
    elif isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", 10**9):
            out.append(f"{at} has {len(value)} entries")
        for n, x in enumerate(value, 1):
            out += against(x, schema.get("items", {}), f"{at}, entry {n}")
    elif isinstance(value, dict):
        out += [f"{at} is missing {k}" for k in schema.get("required", []) if k not in value]
        for k, v in value.items():
            if k in schema.get("properties", {}):
                out += against(v, schema["properties"][k], k if at == "round.json" else f"{at}, {k}")
    return out


def reads_well(r, root):
    errs = []
    bad = lambda ok, text: None if ok else errs.append(text)
    bad(r["id"] == root.name, "id must be the folder's name")
    bad(bool(r.get("areas")) or bool(r.get("review")), "there is nothing to score: add areas or a review")
    bad(r["type"].startswith("fde-") == bool(r.get("explain")), "FDE rounds need explain, and other rounds must not have it")
    bad((r["type"] == "code-review") == bool(r.get("review")), "code-review rounds need review, and other rounds must not have it")
    for n in range(1, r["parts"] + 1):
        bad((root / "parts" / str(n) / "brief.md").exists(), f"part {n} has no brief.md")
    bad((root / "repo").is_dir(), "there is no repo folder")
    bad((root / "repo" / "LICENSE").exists() or (root / "repo" / "LICENSE.md").exists(), "repo needs a LICENSE, so learners may publish their work")
    if errs:
        return errs
    given = [p for d in ("repo", "parts") for p in (root / d).rglob("*") if p.is_file() and "hidden" not in p.parts and p.suffix in (".py", ".md")]
    text = " ".join(p.read_text(encoding="utf-8", errors="replace") for p in given)
    bad(not re.search(r"\b(BUG|FIXME|XXX|planted|hidden test|solution)\b", text), "the learner's files give something away")
    budgets = [int(n) for p in (root / "parts").rglob("test_*.py") for n in re.findall(r"process_time\(\) - \w+ < (\d+)", p.read_text(encoding="utf-8"))]
    bad(r.get("seconds_per_test", 10) >= 1.5 * max(budgets, default=0), f"a test allows {max(budgets, default=0)} seconds of processor time, but is stopped before that")
    if r.get("review"):
        for i in r["review"]["issues"]:
            bad(i["severity"] in engine.SEVERITIES and len(i["why"].split()) > 8, f"issue {i['title']}: severity, or a longer why")
            for p in [i, *i.get("also", [])]:
                f = root / "repo" / p["file"]
                bad(i.get("pr") or f.exists() and p["lines"][1] <= len(f.read_text(encoding="utf-8").splitlines()), f"issue {i['title']} points outside {p['file']}")
        v = r["review"]["verdict"]
        numbered = [bool(i.get("pr")) for i in r["review"]["issues"]]
        bad(all(numbered) if isinstance(v, list) else not any(numbered), "number the pull request on every issue when there are several, and on none when there is one")
        ours = ", ".join(v) if isinstance(v, list) else v
        bad(any(i["severity"] == "blocker" for i in r["review"]["issues"]) and review.read_verdicts(r, ours) is not None, "a review needs a blocker and a verdict")
    return errs


def runs_well(r, root):
    """The start fails where it should, the right answer passes everything, and the tempting one gets caught."""
    if not r["runner"]:
        return []
    errs = []
    bad = lambda ok, text: None if ok else errs.append(text)
    names, ids = {t for a in r["areas"] for t in a["tests"]}, engine.expected(r, r["parts"], hidden=True)
    ends = {x for i in ids for x in i.split(".")[-2:]}
    bad(names <= ends, f"areas name tests that don't exist: {sorted(names - ends)}")
    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / "base"
        engine.overlay(root / "repo", base)
        engine.overlay(root / "parts/1/visible", base)
        engine.install(base, r)
        got = engine.run_tests(base, r, 1, hidden=False)
        fails = sum(not got.get(i) for i in engine.expected(r, 1, hidden=False))
        bad(fails == r["failing_at_start"], f"{fails} visible tests fail at the start, round.json says {r['failing_at_start']}")
        rows, _ = engine.score(base, r, r["parts"])
        already = [x["area"] for x in rows if x["passed"] == x["total"] and x["area"] != "Still working as before"]
        bad(not already, f"already passing before any work: {already}")
        for kind in ("solution", "tempting"):
            if not (root / kind).is_dir():
                errs.append(f"there is no {kind} folder")
                continue
            work = Path(d) / kind
            shutil.copytree(base, work, symlinks=True)
            for n in range(2, r["parts"] + 1):
                engine.overlay(root / "parts" / str(n) / "visible", work)
            engine.overlay(root / kind, work)
            if kind == "solution":
                for again in range(3):            # three times, because a test that fails one time in three is worse than none
                    rows, _ = engine.score(work, r, r["parts"])
                    failing = [x for x in rows if x["passed"] < x["total"]]
                    bad(not failing, f"the solution fails (run {again + 1}): {failing}")
            else:
                seen = engine.run_tests(work, r, r["parts"], hidden=False)
                bad(all(seen.get(i) for i in engine.expected(r, r["parts"], hidden=False)), "the tempting answer should pass every visible test")
                rows, _ = engine.score(work, r, r["parts"])
                bad(any(x["passed"] < x["total"] for x in rows), "the tempting answer passes the hidden tests too")
    return errs


def check(root):
    """Everything wrong with the round in this folder, or an empty list."""
    root = Path(root)
    try:
        r = json.loads((root / "round.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ["there is no round.json in that folder"]
    except ValueError as e:
        return [f"round.json isn't valid JSON: {e}"]
    if errs := against(r, SCHEMA):
        return errs
    if errs := reads_well(r, root):
        return errs
    if engine.root_of(r["id"]).resolve() != root.resolve():           # somebody else's round: let the engine find it
        os.environ["THITA_PACKS"] = os.pathsep.join(filter(None, [str(root.parent), os.environ.get("THITA_PACKS", "")]))
        if engine.root_of(r["id"]).resolve() != root.resolve():
            return [f"there is already a round called {r['id']}. Pick another id"]
    return runs_well(r, root)
