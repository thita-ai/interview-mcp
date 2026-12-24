from django.http import JsonResponse

from bank.http import api, error


@api("GET")
def accounts(request):
    rows = request.customer.accounts.order_by("id")
    return JsonResponse({"accounts": [{"id": a.id, "nickname": a.nickname, "balance_cents": a.balance_cents} for a in rows]})


@api("GET")
def entries(request, account_id):
    account = request.customer.accounts.filter(id=account_id).first()
    if account is None:
        return error(404, "No such account")
    rows = account.entries.order_by("-id")[:50]
    return JsonResponse({"entries": [{"amount_cents": e.amount_cents, "description": e.description} for e in rows]})


@api("GET")
def notices(request):
    rows = request.customer.notices.order_by("-id")[:20]
    return JsonResponse({"notices": [n.text for n in rows]})
