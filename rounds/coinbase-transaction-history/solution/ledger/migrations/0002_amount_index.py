from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("ledger", "0001_initial")]
    operations = [migrations.AddIndex("transaction", models.Index(fields=["account", "amount_cents"], name="txn_account_amount"))]
