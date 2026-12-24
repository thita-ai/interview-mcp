import logging
import random
import time

log = logging.getLogger("intake.retry")


def call(operation, attempts, base_delay, retry_on, sleep=time.sleep):
    """Run operation, trying again after the given errors and waiting about twice as long each time.

    The wait is spread out so that instances which failed together don't all come back together.
    """
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except retry_on as err:
            if attempt == attempts:
                raise
            log.warning("attempt %d failed: %s", attempt, err)
            sleep(base_delay * 2 ** (attempt - 1) * random.uniform(0.75, 1.25))
