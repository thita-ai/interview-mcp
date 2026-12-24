from django.db import models
from django.utils import timezone


class User(models.Model):
    email = models.EmailField(unique=True)
    token = models.CharField(max_length=64, unique=True)


class Account(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="accounts")
    name = models.CharField(max_length=40)


class Asset(models.Model):
    symbol = models.CharField(max_length=8, unique=True)


class Counterparty(models.Model):
    name = models.CharField(max_length=80)


class Transaction(models.Model):
    TYPES = ("buy", "sell", "send", "receive")

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="transactions")
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    counterparty = models.ForeignKey(Counterparty, on_delete=models.PROTECT, null=True)
    type = models.CharField(max_length=8)
    amount_cents = models.BigIntegerField()  # value in USD cents; money leaving the account is negative
    status = models.CharField(max_length=10, default="completed")
    note = models.CharField(max_length=140, blank=True)
    # When it happened.
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["account", "created_at"]), models.Index(fields=["account", "amount_cents"], name="txn_account_amount")]


class Fee(models.Model):
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, related_name="fees")
    kind = models.CharField(max_length=20)
    amount_cents = models.BigIntegerField()
