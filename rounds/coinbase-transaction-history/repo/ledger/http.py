from django.http import JsonResponse


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


def api(view):
    """A read-only JSON endpoint for a signed-in user."""

    def run(request, *args, **kwargs):
        if request.method != "GET":
            return JsonResponse({"error": "Method not allowed"}, status=405)
        if request.api_user is None:
            return JsonResponse({"error": "Sign in first"}, status=401)
        try:
            return view(request, *args, **kwargs)
        except ApiError as e:
            return JsonResponse({"error": e.message}, status=e.status)

    return run
