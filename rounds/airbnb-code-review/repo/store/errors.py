class StoreError(Exception):
    """The store couldn't do what was asked."""


class StoreTimeout(StoreError):
    """No answer in time. A write that times out may or may not have been applied."""


class Unavailable(StoreError):
    """Too few nodes are up for the consistency level asked for. Nothing was written."""
