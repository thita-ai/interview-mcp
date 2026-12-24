import re
from dataclasses import dataclass

from django.conf import settings

from .http import ApiError

PAGE_NUMBER = re.compile(r"[1-9][0-9]{0,5}")


@dataclass
class Page:
    items: list
    number: int
    total: int

    def meta(self):
        return {"page": self.number, "total": self.total}


def page_number(request):
    raw = request.GET.get("page", "1")
    if not PAGE_NUMBER.fullmatch(raw):
        raise ApiError(400, "Page must be a whole number from 1")
    return int(raw)


def paginate(request, queryset, size=None):
    """One page of an ordered queryset. A page past the end is empty, not an error."""
    size = size or settings.PAGE_SIZE
    number = page_number(request)
    start = (number - 1) * size
    return Page(items=list(queryset[start:start + size]), number=number, total=queryset.count())
