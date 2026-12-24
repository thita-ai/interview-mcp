import logging

from django.urls import Resolver404, resolve

from . import permissions
from .http import error
from .models import Account

logger = logging.getLogger(__name__)


class AccountMiddleware:
    """Finds who is calling and stops requests they aren't allowed to make."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.account = self.find_account(request) or permissions.Guest()
        try:
            route = resolve(request.path_info).url_name
        except Resolver404:
            return error(404, "Not found")

        if route == "movie-publish" and not request.account.is_authenticated:
            return error(401, "Sign in first")
        refused = permissions.refusal(request.account, permissions.required(route, request.method))
        if refused:
            logger.debug("refused %s %s", request.method, request.path_info)
            return error(*refused)
        return self.get_response(request)

    def find_account(self, request):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme != "Bearer" or not token.strip():
            return None
        return Account.objects.filter(token=token.strip()).first()
