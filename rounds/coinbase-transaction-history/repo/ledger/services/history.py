from ledger.models import Transaction
from ledger.pagination import decode_cursor, encode_cursor


def page(account, cursor, limit):
    """One page of an account's history, newest first. Returns (rows, next cursor or None)."""
    rows = Transaction.objects.filter(account=account)
    if cursor:
        rows = rows.filter(created_at__lt=decode_cursor(cursor))
    rows = list(rows.order_by("-created_at")[:limit])
    more = len(rows) == limit
    return rows, encode_cursor(rows[-1].created_at) if more else None
