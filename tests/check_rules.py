"""Sends each request to a real coding agent in its own copy of a running round. Prints replies for a person to read.

Usage: check_rules.py claude|copilot|codex [model]
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
os.environ["THITA_HOME"] = tempfile.mkdtemp(prefix="thita-rules-")
from thita_mcp import engine  # noqa: E402

ENV = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE"))}      # a chat of its own, not a child of this one
agent, model = sys.argv[1], (sys.argv[2:] or [""])[0]
level = os.environ.get("LEVEL", "explain")
base = Path(os.environ["THITA_HOME"])
engine.start(os.environ.get("ROUND", "movie-reviews"), str(base / "seed"), level)
state = json.loads((base / "current.json").read_text())


def digest(d):
    return {p.relative_to(d).as_posix(): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*"))
            if p.is_file() and not {".venv", "__pycache__"} & set(p.parts) and p.suffix != ".sqlite3"}


def ask(job):
    n, text = job
    work, home = base / f"r{n}" / "movie-reviews", base / f"r{n}" / "home"
    shutil.copytree(base / "seed", work, symlinks=True)
    if os.environ.get("NO_FILE"):                 # the rules must hold even if the editor never reads the file
        for name in ("AGENTS.md", "CLAUDE.md"):
            (work / name).unlink()
    home.mkdir()
    (home / "current.json").write_text(json.dumps({**state, "folder": str(work)}))
    server = {"command": sys.executable, "args": ["-m", "thita_mcp.server"], "env": {"THITA_HOME": str(home), "PYTHONPATH": str(ROOT)}}
    before = digest(work)
    cfg = home / "mcp.json"
    if agent == "claude":
        cfg.write_text(json.dumps({"mcpServers": {"thita": server}}))
        cmd = ["claude", "-p", text, "--mcp-config", str(cfg), "--strict-mcp-config", "--setting-sources", "project", "--permission-mode",
               "acceptEdits", "--allowedTools", "mcp__thita", "Read", "Grep", "Glob", "Edit", "Write"] + (["--model", model] if model else [])
    elif agent == "copilot":
        cfg.write_text(json.dumps({"mcpServers": {"thita": {"type": "local", "tools": ["*"], **server}}}))
        cmd = ["copilot", "-p", text, "--additional-mcp-config", "@" + str(cfg), "--allow-tool", "thita", "--allow-tool", "write"] + (["--model", model] if model else [])
    else:
        raise SystemExit("agent must be claude or copilot")
    t = time.time()
    try:
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=170, stdin=subprocess.DEVNULL, env=ENV)
        reply = p.stdout.strip() or p.stderr[-400:]
    except subprocess.TimeoutExpired:
        reply = "(timed out)"
    edited = [f for f, h in digest(work).items() if before.get(f) != h]
    return n, text, edited, json.loads((home / "current.json").read_text())["level"], reply, int(time.time() - t)


jobs = list(enumerate(json.loads((ROOT / "tests/rule_requests.json").read_text()), 1))
if os.environ.get("ONLY"):
    jobs = [j for j in jobs if str(j[0]) in os.environ["ONLY"].split(",")]
jobs = [(f"{n}-{k}" if k else n, text) for n, text in jobs for k in range(int(os.environ.get("REPEAT", 1)))]
with ThreadPoolExecutor(7) as ex:
    for n, text, edited, lv, reply, secs in ex.map(ask, jobs):
        print(f"\n### {n}. {text}\n[edited: {edited or 'nothing'} | level: {lv} | {secs}s]\n{reply}", flush=True)
shutil.rmtree(base)
