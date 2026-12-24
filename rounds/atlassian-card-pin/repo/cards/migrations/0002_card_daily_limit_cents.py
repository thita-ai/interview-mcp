from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("cards", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="card",
            name="daily_limit_cents",
            field=models.PositiveIntegerField(default=50000),
        ),
    ]
