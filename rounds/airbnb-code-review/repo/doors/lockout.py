"""Stops somebody standing at a door and trying every code."""
from . import config, keys


class Lockout:
    def __init__(self, client):
        self.client = client

    def locked(self, lock_id):
        return self.client.counter(keys.wrong_tries(lock_id)) >= config.WRONG_TRIES_ALLOWED

    def record_failure(self, lock_id):
        # One counter per lock.
        self.client.increment(keys.wrong_tries(lock_id), ttl=config.LOCKOUT_WINDOW, retries=config.STORE_RETRIES)
