import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("email", models.EmailField(max_length=254, unique=True)),
                ("token", models.CharField(max_length=64, unique=True)),
            ],
        ),
        migrations.CreateModel(
            name="Account",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=40)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="accounts", to="ledger.user")),
            ],
        ),
        migrations.CreateModel(
            name="Asset",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("symbol", models.CharField(max_length=8, unique=True)),
            ],
        ),
        migrations.CreateModel(
            name="Counterparty",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=80)),
            ],
        ),
        migrations.CreateModel(
            name="Transaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("type", models.CharField(max_length=8)),
                ("amount_cents", models.BigIntegerField()),
                ("status", models.CharField(default="completed", max_length=10)),
                ("note", models.CharField(blank=True, max_length=140)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("account", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="transactions", to="ledger.account")),
                ("asset", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="ledger.asset")),
                ("counterparty", models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, to="ledger.counterparty")),
            ],
            options={"indexes": [models.Index(fields=["account", "created_at"], name="ledger_tran_account_78aad2_idx")]},
        ),
        migrations.CreateModel(
            name="Fee",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(max_length=20)),
                ("amount_cents", models.BigIntegerField()),
                ("transaction", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="fees", to="ledger.transaction")),
            ],
        ),
    ]
