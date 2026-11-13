from django.db import migrations

from core.iran_locations import LOCATIONS


def seed(apps, schema_editor):
    Province = apps.get_model("core", "Province")
    City = apps.get_model("core", "City")
    for province_name, cities in LOCATIONS.items():
        province, _ = Province.objects.get_or_create(name=province_name)
        for city_name in dict.fromkeys(cities):  # drop repeats, keep order
            City.objects.get_or_create(province=province, name=city_name)


class Migration(migrations.Migration):
    dependencies = [("core", "0001_locations")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
