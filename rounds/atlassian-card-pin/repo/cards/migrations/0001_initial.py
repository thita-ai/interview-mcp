from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("customers", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="Card",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("token", models.CharField(max_length=32, unique=True)),
                ("last4", models.CharField(max_length=4)),
                ("pin", models.IntegerField()),
                ("status", models.CharField(default="active", max_length=10)),
                ("failed_pin_attempts", models.PositiveSmallIntegerField(default=0)),
                ("pin_changed_at", models.DateTimeField(null=True)),
                ("replaced_by", models.OneToOneField(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="replaces", to="cards.card")),
                ("account", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cards", to="customers.account")),
            ],
        ),
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=30)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("card", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="events", to="cards.card")),
            ],
        ),
    ]
