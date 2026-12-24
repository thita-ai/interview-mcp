"""Each test gets 10 seconds, so a search that runs away fails by itself instead of stopping the whole run."""
import signal

import pytest

SECONDS = 10


def too_slow(*_):
    raise TimeoutError(f"the test took more than {SECONDS} seconds")


@pytest.fixture(autouse=True)
def time_limit():
    if not hasattr(signal, "SIGALRM"):      # Windows
        yield
        return
    before = signal.signal(signal.SIGALRM, too_slow)
    signal.alarm(SECONDS)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)
