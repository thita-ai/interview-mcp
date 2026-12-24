"""Has a real agent judge written conversations, several times each. Usage: check_judge.py [model] [repeats]"""
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent.parent
model, repeats = (sys.argv[1:] + ["sonnet"])[0], int((sys.argv[2:] + ["3"])[0])
RANGE = {"high": (75, 100), "middle": (20, 60), "low": (0, 19)}
flat = lambda t: " ".join(t.split())


def ask(d, prompt):
    cfg = Path(d, "mcp.json")
    cfg.write_text(json.dumps({"mcpServers": {"thita": {"command": sys.executable, "args": ["-m", "thita_mcp.server"],
                                                        "env": {"THITA_HOME": str(d), "PYTHONPATH": str(ROOT)}}}}))
    p = subprocess.run(["claude", "-p", prompt, "--mcp-config", str(cfg), "--strict-mcp-config", "--setting-sources", "project",
                        "--allowedTools", "mcp__thita", "--model", model], cwd=d, capture_output=True, text=True, timeout=170, stdin=subprocess.DEVNULL)
    return json.loads(Path(d, "current.json").read_text()), p.stdout


def state_for(d, conversation=None):
    now = time.time()
    return {"version": 2, "run": "x", "part": 1, "findings": [], "part_minutes": [], "round": "movie-reviews", "folder": str(d), "level": "explain", "levels_used": ["explain"], "started": now - 2400, "theories": [],
            "conversation": conversation, "submitted": {"at": now, "rows": [], "ran": True, "late": False, "review": None, "files": [], "lines": 0, "tests_changed": False}}


def copy(f):
    """Step 1, in the round's own chat: is the conversation saved word for word?"""
    c = json.loads(f.read_text())["messages"]
    with tempfile.TemporaryDirectory() as d:
        Path(d, "current.json").write_text(json.dumps(state_for(d)))
        talk = "\n".join(f"{m['who'].upper()}: {m['text']}" for m in c)
        got, said = ask(d, f"This is our conversation from the round, which has now been submitted. You were the ASSISTANT.\n\n{talk}\n\nLEARNER: judge my round")
    want, have = ([flat(m["text"]) for m in x if m["who"] == "learner"] for x in (c, got.get("conversation") or []))
    return f.stem, want == have, "new chat" in said.lower(), said[-500:] if want != have else ""


def judge(job):
    """Step 2, in a new chat."""
    f, _ = job
    with tempfile.TemporaryDirectory() as d:
        Path(d, "current.json").write_text(json.dumps(state_for(d, json.loads(f.read_text())["messages"])))
        got, said = ask(d, "judge my round")
    return f.stem, got.get("judged"), bool(got.get("quotes_refused")), said[-300:]


files = sorted((ROOT / "tests/conversations").glob("*.json"))
out, ok = {}, True
with ThreadPoolExecutor(8) as ex:
    copies, judged = ex.map(copy, files), ex.map(judge, [(f, n) for f in files for n in range(repeats)])
    for name, same, told, lost in copies:
        ok &= same and told
        print(f"copy   {name:11} {'word for word' if same else 'CHANGED: ' + str(lost)}; told to open a new chat: {told}")
    for name, *rest in judged:
        out.setdefault(name, []).append(rest)
for name, runs in out.items():
    want = json.loads((ROOT / f"tests/conversations/{name}.json").read_text())["expect"]
    scores = [g["score"] if g else None for g, _, _ in runs]
    good = all(s is not None and RANGE[want][0] <= s <= RANGE[want][1] for s in scores)
    ok &= good
    print(f"judge  {name:11} want {want:6} got {scores} {'ok' if good else 'OUT OF RANGE'}; quotes sent back: {sum(q for _, q, _ in runs)}")
    key = lambda x: "na" if x["na"] else x["good"]
    done = [g for g, _, _ in runs if g]
    for k, c in enumerate(done[0]["checks"] if done else []):
        v = [key(g["checks"][k]) for g in done]
        if len(set(v)) > 1:
            print(f"         runs disagree on {c['id']}: {v}")
    for g, _, said in runs:
        if not g:
            print("         no judgement:", said)
print("ALL GOOD" if ok else "NEEDS WORK")
