from django.conf import settings

from ledger.http import ApiError


def page_size(params):
    raw = params.get("limit", str(settings.DEFAULT_PAGE_SIZE))
    if not (raw.isascii() and raw.isdigit() and 1 <= int(raw) <= settings.MAX_PAGE_SIZE):
        raise ApiError(400, f"limit must be from 1 to {settings.MAX_PAGE_SIZE}")
    return int(raw)
