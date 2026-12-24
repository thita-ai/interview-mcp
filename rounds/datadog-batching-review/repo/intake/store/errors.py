class StoreError(Exception):
    pass


class StoreUnavailable(StoreError):
    """The store refused the request or couldn't be reached. Nothing in it was written."""


class TooLarge(StoreError):
    """The request is over the size limit. Nothing was written, and sending it again won't help."""
