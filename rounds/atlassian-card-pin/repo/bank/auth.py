from customers.models import Customer


class CustomerMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        kind, _, token = request.headers.get("Authorization", "").partition(" ")
        request.customer = Customer.objects.filter(token=token).first() if kind == "Bearer" and token else None
        return self.get_response(request)
