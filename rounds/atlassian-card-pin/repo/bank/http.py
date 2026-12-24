import json

from django.http import JsonResponse


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


def body(request):
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        raise ApiError(400, "Body must be JSON") from None
    if not isinstance(data, dict):
        raise ApiError(400, "Body must be a JSON object")
    return data


def error(status, message):
    return JsonResponse({"error": message}, status=status)


def api(*methods):
    """A JSON endpoint for a signed-in customer."""

    def wrap(view):
        def run(request, *args, **kwargs):
            if request.method not in methods:
                return error(405, "Method not allowed")
            if request.customer is None:
                return error(401, "Sign in first")
            try:
                return view(request, *args, **kwargs)
            except ApiError as e:
                return error(e.status, e.message)

        return run

    return wrap
