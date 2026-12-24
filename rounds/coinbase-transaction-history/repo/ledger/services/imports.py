"""Brings in history from a partner when a customer moves their account to us.

A statement is a CSV file with the columns time, type, asset and amount_cents.
"""
import csv
from datetime import datetime, timezone

from django.db import transaction

from ledger.models import Asset, Transaction


@transaction.atomic
def import_statement(account, lines):
    made = []
    for row in csv.DictReader(lines):
        asset, _ = Asset.objects.get_or_create(symbol=row["asset"].upper())
        when = datetime.strptime(row["time"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        made.append(Transaction(account=account, asset=asset, type=row["type"], amount_cents=int(row["amount_cents"]),
                                note="Imported", created_at=when))
    return Transaction.objects.bulk_create(made)
