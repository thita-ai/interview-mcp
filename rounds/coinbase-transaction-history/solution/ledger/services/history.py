from django.db.models import Q

from ledger.http import ApiError
from ledger.models import Transaction
from ledger.pagination import decode_cursor, encode_cursor

SORTS = {"newest": "created_at", "amount": "amount_cents"}


def page(account, cursor, limit, sort="newest", kind=None, asset=None):
    """One page of an account's history. Returns (rows, next cursor or None)."""
    if sort not in SORTS or (kind is not None and kind not in Transaction.TYPES):
        raise ApiError(400, "Unknown sort or type")
    field, view = SORTS[sort], [sort, kind, asset]
    rows = Transaction.objects.filter(account=account)
    if kind is not None:
        rows = rows.filter(type=kind)
    if asset is not None:
        rows = rows.filter(asset__symbol=asset)
    if cursor:
        key, row_id = decode_cursor(cursor, view)
        rows = rows.filter(Q(**{f"{field}__lt": key}) | Q(**{field: key, "id__lt": row_id}))
    rows = list(rows.select_related("asset", "counterparty").prefetch_related("fees").order_by(f"-{field}", "-id")[: limit + 1])
    if len(rows) <= limit:
        return rows, None
    rows = rows[:limit]
    last = rows[-1]
    key = last.amount_cents if sort == "amount" else last.created_at.isoformat()
    return rows, encode_cursor(view, key, last.id)
