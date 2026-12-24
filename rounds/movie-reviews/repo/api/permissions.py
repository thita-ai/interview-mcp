"""Who may call what. Routes are named in the controllers; anything not listed here is open to everyone."""

PUBLIC = "public"
SIGNED_IN = "signed in"
ADMIN = "admin"


class Guest:
    """Stands in for the account when nobody is signed in, so read paths can ask it questions."""

    pk = None
    username = ""
    is_authenticated = False
    is_admin = False


RULES = {
    "movie-list": {"POST": ADMIN},
    "movie-detail": {"PATCH": ADMIN},
    "movie-publish": {"POST": ADMIN},
    "movie-reviews": {"POST": SIGNED_IN},
    "review-detail": {"PATCH": SIGNED_IN, "DELETE": SIGNED_IN},
    "review-flag": {"POST": SIGNED_IN},
    "actor-list": {"POST": ADMIN},
    "follow": {"POST": SIGNED_IN, "DELETE": SIGNED_IN},
    "watchlist": {"GET": SIGNED_IN, "POST": SIGNED_IN},
    "watchlist-item": {"DELETE": SIGNED_IN},
    "notifications": {"GET": SIGNED_IN},
    "notifications-read": {"POST": SIGNED_IN},
    "notification-read": {"POST": SIGNED_IN},
    "me": {"GET": SIGNED_IN},
    "my-reviews": {"GET": SIGNED_IN},
    "flag-queue": {"GET": ADMIN},
    "review-hide": {"POST": ADMIN},
    "review-restore": {"POST": ADMIN},
    "review-dismiss": {"POST": ADMIN},
}


def required(route, method):
    return RULES.get(route, {}).get(method, PUBLIC)


def refusal(account, level):
    """None when the account may go ahead, otherwise the status and message to answer with."""
    if level == ADMIN:
        if account is None:
            return 401, "Sign in first"
        if not account.is_admin:
            return 403, "Admins only"
    elif level == SIGNED_IN and not account.is_authenticated:
        return 401, "Sign in first"
    return None
