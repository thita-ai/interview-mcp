"""What the server needs from a processor."""


class Overloaded(Exception):
    """We can't take this record now. The server answers 503 and the sender tries again."""


class Processor:
    def submit(self, record):
        """Take responsibility for a record, or raise Overloaded or StoreError.

        Returning means the sender is told 202 and forgets the record. It is called on the server's event loop.
        """
        raise NotImplementedError

    def close(self):
        """Called once at shutdown, after the last submit. The process exits when it returns."""
