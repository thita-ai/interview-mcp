"""The log record, and checking what a sender gave us."""
import json
import uuid
from dataclasses import asdict, dataclass, field

LEVELS = ("debug", "info", "warn", "error")


class Invalid(ValueError):
    pass


@dataclass
class Record:
    id: str
    tenant: str
    service: str
    level: str
    message: str
    received_at: float
    attributes: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


def parse(body, tenant, now, config):
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise Invalid("body is not JSON")
    if not isinstance(data, dict):
        raise Invalid("body must be an object")
    service, message = data.get("service"), data.get("message")
    level, attributes = data.get("level", "info"), data.get("attributes", {})
    if not isinstance(service, str) or not 0 < len(service) <= 100:
        raise Invalid("service must be 1 to 100 characters")
    if not isinstance(message, str) or len(message.encode("utf-8", "replace")) > config.max_message_bytes:
        raise Invalid("message must be text of at most 32 KiB")
    if level not in LEVELS:
        raise Invalid(f"level must be one of {', '.join(LEVELS)}")
    if not isinstance(attributes, dict):
        raise Invalid("attributes must be an object")
    return Record(uuid.uuid4().hex, tenant, service, level, message, now, attributes)
