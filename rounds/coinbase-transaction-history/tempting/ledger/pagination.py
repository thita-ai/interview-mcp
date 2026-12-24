import base64
from datetime import datetime

from ledger.http import ApiError


def encode_cursor(key, row_id):
    return base64.urlsafe_b64encode(f"{key}|{row_id}".encode()).decode()


def decode_cursor(cursor):
    try:
        key, _, row_id = base64.urlsafe_b64decode(cursor).decode().partition("|")
        if not key.lstrip("-").isdigit():
            key = datetime.fromisoformat(key)
        return key, int(row_id) if row_id else None
    except Exception:
        raise ApiError(400, "Bad cursor") from None
