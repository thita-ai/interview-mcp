from django.db import migrations, models

from cards import processor


def pad(apps, schema_editor):
    for card in apps.get_model("cards", "Card").objects.all():
        if len(card.pin) < 4:
            card.pin = card.pin.zfill(4)
            card.save(update_fields=["pin"])
            if card.status != "replaced":
                processor.load_pin(card.token, card.pin)


class Migration(migrations.Migration):
    dependencies = [("cards", "0002_card_daily_limit_cents")]
    operations = [
        migrations.AlterField(model_name="card", name="pin", field=models.CharField(max_length=4)),
        migrations.AddField(model_name="card", name="earlier_pins", field=models.JSONField(default=list)),
        migrations.RunPython(pad),
    ]
