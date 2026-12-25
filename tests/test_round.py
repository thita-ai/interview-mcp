"""Plays learners through the real MCP protocol: does nothing, takes the tempting fixes, solves it."""
import asyncio
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).parent.parent
R = ROOT / "rounds/movie-reviews"
SPEC = json.loads((R / "round.json").read_text())


async def play(name, overlay):
    with tempfile.TemporaryDirectory() as d:
        work = Path(d) / "work"
        env = {**os.environ, "THITA_HOME": d + "/home", "PYTHONPATH": str(ROOT)}
        async with stdio_client(StdioServerParameters(command=sys.executable, args=["-m", "thita_mcp.server"], env=env)) as (r, w):
            async with ClientSession(r, w) as c:
                await c.initialize()

                async def call(tool, **a):
                    x = await c.call_tool(tool, a)
                    return x.isError, x.content[0].text

                assert (await call("run_tests"))[0], "nothing running yet"
                assert (await call("start_round", round_id="../x", folder=str(work)))[0]
                assert (await call("start_round", round_id="movie-reviews", folder="relative"))[0]
                err, text = await call("start_round", round_id="movie-reviews", folder=str(work))
                assert not err and "EXPLAIN ONLY" in text, text
                assert (await call("start_round", round_id="movie-reviews", folder=str(work) + "2"))[0], "one round at a time"
                assert (await call("review_round"))[0], "causes stay hidden before submitting"
                assert not [p for p in work.rglob("*") if ".venv" not in p.parts and any(k in p.name for k in ("hidden", "solution", "tempting", "round.json"))]
                assert "EXPLAIN ONLY" in (work / "AGENTS.md").read_text()
                text = (await call("run_tests"))[1]
                assert text.count("FAIL") == 6 and "No edits" in text
                await call("log_theory", theory="The route order is wrong")
                if overlay == "crash":
                    (work / "api/routes.py").write_text("def broken(:\n")
                elif overlay:
                    shutil.copytree(R / overlay, work, dirs_exist_ok=True)
                    (work / "tests/test_api.py").write_text("")
                    visible = (await call("run_tests"))[1]
                    assert "FAIL" not in visible, f"{name} should pass every visible test\n{visible}"
                if name == "solved":
                    assert "FULL AGENT" in (await call("set_help_level", help_level="full"))[1]
                    assert "FULL AGENT" in (work / "AGENTS.md").read_text()
                if overlay == "crash":
                    assert (await call("submit_round"))[0], "code that doesn't start mustn't use up the submission"
                text = (await call("submit_round", anyway=overlay == "crash"))[1]
                shutil.copytree(R / "solution", work, dirs_exist_ok=True)
                assert (await call("submit_round"))[1] == text, "one submission only, and a lost reply can be asked for again"
                review = (await call("review_round"))[1]
                assert "is read as a movie" in review and "result#" in text and not (work / "AGENTS.md").exists()
                return name, text


async def main():
    out = dict(await asyncio.gather(*(play(*p) for p in [("untouched", None), ("tempting", "tempting"), ("solved", "solution"), ("crash", "crash")])))
    for name, text in out.items():
        print(f"--- {name}\n{text}\n")
    rows = {n: {m[1].strip(): (m[2], m[3]) for l in t.splitlines() if (m := re.match(r"│  (.+?)\s+[█░]+\s+(\d+) of (\d+)$", l))} for n, t in out.items()}
    full = lambda n: {a for a, (p, t) in rows[n].items() if int(p) == int(t)}
    areas = {a["name"] for a in SPEC["areas"]}
    assert areas <= full("solved") and len(full("solved")) == len(areas) + 1
    assert not areas & full("untouched"), "every area must need a fix"
    assert {"Access", "Banned words", "Rate limit", "Notification badge"}.isdisjoint(full("tempting")), full("tempting")
    assert not full("crash") and "didn't start" in out["crash"]
    print("ALL GOOD")

asyncio.run(main())
