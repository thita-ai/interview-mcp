import signal

import pytest


@pytest.fixture(autouse=True)
def no_hanging():
    """Fail a test that never finishes, so the rest still run. Skipped where the system has no alarm signal."""
    if not hasattr(signal, "SIGALRM"):
        yield
        return

    def give_up(*_):
        raise TimeoutError("This test did not finish. Is something waiting for itself?")

    old = signal.signal(signal.SIGALRM, give_up)
    signal.setitimer(signal.ITIMER_REAL, 25)
    yield
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, old)
