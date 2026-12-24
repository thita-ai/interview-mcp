from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cards", "0002_card_daily_limit_cents")]
    operations = [
        migrations.CreateModel(
            name="UsedPin",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                ("pin", models.CharField(max_length=4)),
                ("card", models.ForeignKey(on_delete=models.CASCADE, related_name="used_pins", to="cards.card")),
            ],
        ),
    ]
