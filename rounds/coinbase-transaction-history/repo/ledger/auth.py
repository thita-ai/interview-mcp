from ledger.models import User


class UserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        kind, _, token = request.headers.get("Authorization", "").partition(" ")
        request.api_user = User.objects.filter(token=token).first() if kind == "Bearer" and token else None
        return self.get_response(request)
