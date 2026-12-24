from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=80)
    token = models.CharField(max_length=64, unique=True)


class Account(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="accounts")
    nickname = models.CharField(max_length=40)
    balance_cents = models.BigIntegerField(default=0)


class Entry(models.Model):
    """One line on a statement. Money out is negative."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="entries")
    amount_cents = models.BigIntegerField()
    description = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)


class Notice(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="notices")
    text = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)
