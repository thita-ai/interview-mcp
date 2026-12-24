"""Runs the learner's tests in their own process, notes each result as it lands, and stops any single test that hangs."""
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path

DROP = ("DJANGO_SETTINGS_MODULE", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONWARNINGS", "PYTHONOPTIMIZE", "PYTHONDONTWRITEBYTECODE", "VIRTUAL_ENV",
        "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "UV_PYTHON", "UV_PROJECT", "UV_PROJECT_ENVIRONMENT", "UV_CONFIG_FILE", "THITA_HOME", "THITA_ROUNDS")
MAX_OUTPUT = 5_000_000


def clean_env(extra=None):
    """The learner's own settings must not change how a round is set up or scored."""
    return {**{k: v for k, v in os.environ.items() if k not in DROP}, "PYTHONIOENCODING": "utf-8", **(extra or {})}


def kill(p):
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        pass
    p.kill()
    p.wait()


def run(cmd, cwd, timeout, env=None, stop=lambda: False):
    """Run a command and everything it starts. Returns (exit code, last part of its output). Stops it on time, size or stop()."""
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    end, why = time.monotonic() + timeout, ""
    with tempfile.TemporaryFile() as out:         # has no name, so nothing is left behind if we're stopped
        p = subprocess.Popen([str(c) for c in cmd], cwd=cwd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=clean_env(env), **group)
        try:
            while p.poll() is None:
                if time.monotonic() > end:
                    why = f"\nStopped after {timeout} seconds."
                elif os.fstat(out.fileno()).st_size > MAX_OUTPUT:
                    why = "\nStopped: it printed too much."
                elif stop():
                    why = "\nStopped."
                if why:
                    break
                time.sleep(.03)
        finally:
            kill(p)                      # also clears up anything the command left running
        out.seek(max(0, os.fstat(out.fileno()).st_size - 4000))
        text = out.read().decode("utf-8", "replace")
    return (1 if why else p.returncode), text + why


def read_results(f):
    """Lines are "start <id>", "ok <id>" or "bad <id>". Returns ({test: passed}, test still running or None)."""
    got, running = {}, None
    if f.exists():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            word, _, name = line.partition(" ")
            if word == "start":
                running = name
            elif word in ("ok", "bad"):
                got[name] = got.get(name, True) and word == "ok"
                running = None if running == name else running
    return got, running


def run_tests(cmd, cwd, each, total, env):
    """Run a whole suite. A test over `each` seconds is stopped and marked as failed, and the rest still run."""
    out, end, skip = Path(cwd).parent / "thita-results", time.monotonic() + total, []
    while True:
        seen = {"line": None, "at": time.monotonic()}

        def stuck():
            now = out.stat().st_size if out.exists() else 0
            if now != seen["line"]:
                seen.update(line=now, at=time.monotonic())
            return bool(now) and read_results(out)[1] is not None and time.monotonic() - seen["at"] > each

        with open(out, "a", encoding="utf-8") as f:
            f.write("")
        run(cmd, cwd, max(1, end - time.monotonic()), {**env, "THITA_RESULTS": str(out), "THITA_SKIP": "\n".join(skip)}, stuck)
        got, running = read_results(out)
        if running is None:
            return got
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"\nbad {running}\n")
        got[running] = False
        skip = sorted(got)
        if time.monotonic() > end:
            return got
