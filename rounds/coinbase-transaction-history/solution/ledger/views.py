from django.http import JsonResponse

from ledger.http import ApiError, api
from ledger.models import Transaction
from ledger.params import page_size
from ledger.serializers import transaction_json
from ledger.services import balances as totals, history


def own_account(request, account_id):
    account = request.api_user.accounts.filter(id=account_id).first()
    if account is None:
        raise ApiError(404, "No such account")
    return account


@api
def accounts(request):
    rows = request.api_user.accounts.order_by("id")
    return JsonResponse({"accounts": [{"id": a.id, "name": a.name} for a in rows]})


@api
def balances(request, account_id):
    return JsonResponse({"balances": totals.by_asset(own_account(request, account_id))})


@api
def transactions(request, account_id):
    account = own_account(request, account_id)
    limit = page_size(request.GET)
    q = request.GET
    rows, next_cursor = history.page(account, q.get("cursor"), limit, q.get("sort", "newest"), q.get("type"), q.get("asset"))
    return JsonResponse({"transactions": [transaction_json(t) for t in rows], "next_cursor": next_cursor})


@api
def transaction(request, transaction_id):
    txn = Transaction.objects.filter(id=transaction_id, account__user=request.api_user).first()
    if txn is None:
        raise ApiError(404, "No such transaction")
    return JsonResponse(transaction_json(txn))
