from pathlib import Path

from django.core.files.base import ContentFile
from django.db import migrations


IMAGES = ('hero-car', 'care-essentials', 'hero-paint')


def install_banners(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    images = Path(__file__).resolve().parent.parent / 'initial_homepage_images'
    for name in IMAGES:
        # Uploaded replacements are owned by the shop and must not be overwritten.
        for item in HomeItem.objects.using(schema_editor.connection.alias).filter(
            section__key='hero', image=f'homepage/initial/{name}.webp',
        ):
            filename = f'{name}-banner.webp'
            destination = f'homepage/initial/{filename}'
            storage = item.image.storage
            if not storage.exists(destination):
                destination = storage.save(destination, ContentFile((images / filename).read_bytes()))
            item.image = destination
            item.save(using=schema_editor.connection.alias, update_fields=['image'])


def restore_photos(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    for name in IMAGES:
        HomeItem.objects.using(schema_editor.connection.alias).filter(
            section__key='hero', image=f'homepage/initial/{name}-banner.webp',
        ).update(image=f'homepage/initial/{name}.webp')


class Migration(migrations.Migration):
    dependencies = [('pages', '0005_seed_homepage')]
    operations = [migrations.RunPython(install_banners, restore_photos)]
