"""Copied next to the learner's code when grading pytest rounds. Notes each test as it starts and ends."""
import os
import signal
import threading
import time


def stop_with(parent):
    """If the server is killed, end too, and take along whatever the tests started. Otherwise a looping test would run for ever."""
    while os.getppid() == parent:
        time.sleep(1)
    if os.name != "nt" and os.getpgrp() == os.getpid():      # we lead our own group, so this reaches only what we started
        os.killpg(0, signal.SIGKILL)
    os._exit(1)


threading.Thread(target=stop_with, args=(os.getppid(),), daemon=True).start()


def name(nodeid):
    path, *rest = nodeid.split("[")[0].split("::")
    return ".".join([path.removesuffix(".py").replace("\\", "/").replace("/", "."), *rest])


def note(word, nodeid):
    with open(os.environ["THITA_RESULTS"], "a", encoding="utf-8") as f:
        f.write(f"{word} {name(nodeid)}\n")


def pytest_collection_modifyitems(items):
    done = set(os.environ.get("THITA_SKIP", "").splitlines())
    items[:] = [i for i in items if name(i.nodeid) not in done]


def pytest_runtest_logstart(nodeid, location):
    note("start", nodeid)


def pytest_runtest_logreport(report):
    if report.failed or report.skipped or hasattr(report, "wasxfail"):
        note("bad", report.nodeid)
    elif report.when == "teardown":
        note("ok", report.nodeid)
