from django.db import migrations, models
from django.db.models import F


def flip_status(apps, schema_editor):
    """Old meaning: 0 = active, 1 = inactive. New meaning: 1 = active, 0 = inactive."""
    apps.get_model("catalog", "Product").objects.update(status=1 - F("status"))


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="product",
            name="status",
            field=models.PositiveSmallIntegerField(
                choices=[(0, "غیرفعال"), (1, "فعال")], default=1, verbose_name="وضعیت"
            ),
        ),
        migrations.RunPython(flip_status, flip_status),
    ]
