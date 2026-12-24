from django.db.models import Sum

from ledger.models import Transaction


def by_asset(account):
    rows = (Transaction.objects.filter(account=account, status="completed")
            .values("asset__symbol").annotate(total=Sum("amount_cents")).order_by("asset__symbol"))
    return {r["asset__symbol"]: r["total"] for r in rows}
