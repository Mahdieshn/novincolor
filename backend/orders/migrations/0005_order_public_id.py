from django.db import migrations, models

import orders.models


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0004_order_tracking_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="public_id",
            field=models.CharField(
                default=orders.models.new_public_id,
                editable=False,
                max_length=12,
                unique=True,
                verbose_name="کد سفارش مشتری",
            ),
        ),
    ]
