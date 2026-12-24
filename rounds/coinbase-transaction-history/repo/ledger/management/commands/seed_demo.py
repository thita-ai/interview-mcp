from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from ledger.models import Account, Asset, Counterparty, Fee, Transaction, User


class Command(BaseCommand):
    help = "A demo user with some history. Token: demo"

    def handle(self, *args, **options):
        user, _ = User.objects.get_or_create(email="demo@example.com", defaults={"token": "demo"})
        account, _ = Account.objects.get_or_create(user=user, name="Main")
        btc, _ = Asset.objects.get_or_create(symbol="BTC")
        shop, _ = Counterparty.objects.get_or_create(name="Corner Shop")
        now = timezone.now()
        for n in range(60):
            txn = Transaction.objects.create(account=account, asset=btc, counterparty=shop, type=Transaction.TYPES[n % 4],
                                             amount_cents=(n % 7 + 1) * 500, created_at=now - timedelta(minutes=n // 3))
            Fee.objects.create(transaction=txn, kind="network", amount_cents=25)
        self.stdout.write(f"Account {account.id} has 60 transactions.")
