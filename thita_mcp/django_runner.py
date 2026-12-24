"""Copied next to the learner's code when grading Django rounds. Notes each test as it starts and ends."""
import os
import signal
import threading
import time
import unittest

from django.test.runner import DiscoverRunner
from django.test.utils import iter_test_cases


def stop_with(parent):
    """If the server is killed, end too, and take along whatever the tests started. Otherwise a looping test would run for ever."""
    while os.getppid() == parent:
        time.sleep(1)
    if os.name != "nt" and os.getpgrp() == os.getpid():      # we lead our own group, so this reaches only what we started
        os.killpg(0, signal.SIGKILL)
    os._exit(1)


threading.Thread(target=stop_with, args=(os.getppid(),), daemon=True).start()


def note(word, test):
    with open(os.environ["THITA_RESULTS"], "a", encoding="utf-8") as f:
        f.write(f"{word} {test.id()}\n")


class Result(unittest.TextTestResult):
    def startTest(self, test):
        note("start", test)
        self.fine = False
        super().startTest(test)

    def addSuccess(self, test):
        self.fine = True                 # skipped, expected failures and errors never count as passing
        super().addSuccess(test)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            note("bad", test)

    def addError(self, test, err):
        self.fine = False                # an error while cleaning up comes after success
        super().addError(test, err)

    def stopTest(self, test):
        note("ok" if self.fine else "bad", test)
        super().stopTest(test)


class Runner(DiscoverRunner):
    def get_resultclass(self):
        return Result

    def build_suite(self, *args, **kwargs):
        done = set(os.environ.get("THITA_SKIP", "").splitlines())
        return unittest.TestSuite(t for t in iter_test_cases(super().build_suite(*args, **kwargs)) if t.id() not in done)
