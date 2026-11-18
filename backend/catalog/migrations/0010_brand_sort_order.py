from django.db import migrations, models


def number_existing_brands(apps, schema_editor):
    """Keep today's (alphabetical) order as the starting manual order."""
    Brand = apps.get_model("catalog", "Brand")
    for position, brand in enumerate(Brand.objects.order_by("name"), start=1):
        Brand.objects.filter(pk=brand.pk).update(sort_order=position)


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0009_product_search_keywords"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="brand",
            options={"ordering": ["sort_order", "name"], "verbose_name": "برند", "verbose_name_plural": "برندها"},
        ),
        migrations.AddField(
            model_name="brand",
            name="sort_order",
            field=models.PositiveIntegerField(default=0, verbose_name="ترتیب"),
        ),
        migrations.RunPython(number_existing_brands, migrations.RunPython.noop),
    ]
