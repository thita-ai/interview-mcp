from django.http import JsonResponse

from bank.http import ApiError, api, body

from .models import Card
from .services import issuing, lifecycle, pins, withdrawals as cash


def view_of(card):
    return {"id": card.id, "account": card.account_id, "last4": card.last4, "status": card.status,
            "failed_pin_attempts": card.failed_pin_attempts, "daily_limit_cents": card.daily_limit_cents}


def own_card(request, card_id):
    card = Card.objects.select_related("account").filter(id=card_id, account__customer=request.customer).first()
    if card is None:
        raise ApiError(404, "No such card")
    return card


@api("GET", "POST")
def cards(request):
    if request.method == "GET":
        rows = Card.objects.filter(account__customer=request.customer).order_by("id")
        return JsonResponse({"cards": [view_of(c) for c in rows]})
    data = body(request)
    account = request.customer.accounts.filter(id=data.get("account")).first()
    if account is None:
        raise ApiError(404, "No such account")
    card = issuing.issue(account)
    return JsonResponse({**view_of(card), "pin": card.pin}, status=201)


@api("GET")
def card(request, card_id):
    return JsonResponse(view_of(own_card(request, card_id)))


@api("PATCH")
def pin(request, card_id):
    card = own_card(request, card_id)
    data = body(request)
    if "pin" not in data:
        raise ApiError(400, "pin is required")
    try:
        new_pin = int(data["pin"])
    except (TypeError, ValueError):
        raise ApiError(400, "pin must be a number") from None
    pins.change_pin(card, new_pin)
    return JsonResponse(view_of(card))


@api("POST")
def verify_pin(request, card_id):
    card = own_card(request, card_id)
    return JsonResponse({"valid": pins.check_pin(card, body(request).get("pin"))})


@api("POST")
def withdrawals(request, card_id):
    card = own_card(request, card_id)
    data = body(request)
    entry = cash.withdraw(card, data.get("pin"), data.get("amount_cents"))
    return JsonResponse({"amount_cents": -entry.amount_cents, "balance_cents": card.account.balance_cents}, status=201)


@api("POST", "DELETE")
def freeze(request, card_id):
    card = own_card(request, card_id)
    lifecycle.set_frozen(card, request.method == "POST")
    return JsonResponse(view_of(card))


@api("POST")
def replace(request, card_id):
    card = own_card(request, card_id)
    return JsonResponse(view_of(lifecycle.replace(card)), status=201)
