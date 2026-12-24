import json

from django.core.exceptions import RequestDataTooBig
from django.http import JsonResponse


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def body_of(request):
    """The request body as a dict. Anything we couldn't store or send back is refused here."""
    try:
        data = json.loads(request.body or b"{}")
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError, RequestDataTooBig):
        raise ApiError(400, "Body must be JSON")
    if not isinstance(data, dict):
        raise ApiError(400, "Body must be a JSON object")
    return data


def error(status, message):
    return JsonResponse({"error": message}, status=status)


def endpoint(**methods):
    """Send each HTTP method to its controller function and turn ApiError into a response."""

    def view(request, **kwargs):
        handler = methods.get(request.method)
        if handler is None:
            return error(405, "Method not allowed")
        try:
            status, data = handler(request, **kwargs)
        except ApiError as e:
            return error(e.status, e.message)
        return JsonResponse(data, status=status)

    return view
