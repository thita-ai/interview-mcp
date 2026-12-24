"""The log store. One request writes any number of records, up to MAX_REQUEST_BYTES of JSON."""
import json
from dataclasses import dataclass, field

from .errors import TooLarge

MAX_REQUEST_BYTES = 1024 * 1024


@dataclass
class WriteResult:
    rejected: list = field(default_factory=list)     # ids not stored this time; every other record was


def encode(records):
    """The request body, exactly as it goes over the wire."""
    return json.dumps({"records": [r.to_dict() for r in records]}, ensure_ascii=False).encode("utf-8", "replace")


class StoreClient:
    def __init__(self, transport):
        self.transport = transport

    def write(self, records):
        """Store records. Raises StoreUnavailable or TooLarge when nothing was written.

        A busy shard can turn away single records. They are listed in the result and can be sent again.
        The store keeps whatever it is sent: a record sent twice is stored, and billed, twice.
        """
        body = encode(records)
        if len(body) > MAX_REQUEST_BYTES:
            raise TooLarge(f"{len(body)} bytes")
        return WriteResult(rejected=list(self.transport.send(body)))
