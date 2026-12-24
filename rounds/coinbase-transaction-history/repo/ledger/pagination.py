"""Cursors: where a page ended, packed so that clients just hand it back."""
import base64
from datetime import datetime


def encode_cursor(moment: datetime) -> str:
    return base64.urlsafe_b64encode(moment.isoformat(timespec="milliseconds").encode()).decode()


def decode_cursor(cursor: str) -> datetime:
    return datetime.fromisoformat(base64.urlsafe_b64decode(cursor).decode())
