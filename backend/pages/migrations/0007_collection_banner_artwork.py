from pathlib import Path

from django.core.files.base import ContentFile
from django.db import migrations


IMAGES = ('collection-polish', 'collection-microfiber')


def install_banners(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    alias = schema_editor.connection.alias
    images = Path(__file__).resolve().parent.parent / 'initial_homepage_images'
    for name in IMAGES:
        # Preserve uploaded replacements; only upgrade the original seed photos.
        for item in HomeItem.objects.using(alias).filter(
            section__key='collections', image=f'homepage/initial/{name}.webp',
        ):
            filename = f'{name}-banner.webp'
            destination = f'homepage/initial/{filename}'
            storage = item.image.storage
            if not storage.exists(destination):
                destination = storage.save(destination, ContentFile((images / filename).read_bytes()))
            item.image = destination
            item.save(using=alias, update_fields=['image'])


def restore_photos(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    for name in IMAGES:
        HomeItem.objects.using(schema_editor.connection.alias).filter(
            section__key='collections', image=f'homepage/initial/{name}-banner.webp',
        ).update(image=f'homepage/initial/{name}.webp')


class Migration(migrations.Migration):
    dependencies = [('pages', '0006_hero_banner_artwork')]
    operations = [migrations.RunPython(install_banners, restore_photos)]
