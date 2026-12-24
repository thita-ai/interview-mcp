"""Cursors: the sort key and id of the last row, and the view they belong to."""
import base64
import json
from datetime import datetime

from ledger.http import ApiError


def encode_cursor(view, key, row_id):
    return base64.urlsafe_b64encode(json.dumps({"v": view, "k": key, "i": row_id}).encode()).decode()


def decode_cursor(cursor, view):
    """(key, id)."""
    by_amount = view[0] == "amount"
    try:
        text = base64.b64decode(cursor.encode("ascii"), altchars=b"-_", validate=True).decode()
        if text.startswith("{"):
            data = json.loads(text)
            if data["v"] != view or type(data["i"]) is not int:
                raise ValueError
            key = data["k"]
            if by_amount:
                if type(key) is not int:
                    raise ValueError
                return key, data["i"]
            return datetime.fromisoformat(key), data["i"]
        raise ValueError
    except (ValueError, KeyError, TypeError):
        raise ApiError(400, "Bad cursor") from None
