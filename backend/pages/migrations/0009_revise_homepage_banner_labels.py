from pathlib import Path

from django.core.files.base import ContentFile
from django.db import migrations


BANNERS = (
    ('hero', 'care-essentials', 'کشف محصولات نظافت', 'دیدن محصولات نظافت'),
    ('collections', 'collection-polish', 'کشف پولیش‌ها و واکس‌ها', 'دیدن پولیش‌ها و واکس‌ها'),
)


def replace_banners(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    items = HomeItem.objects.using(schema_editor.connection.alias)
    images = Path(__file__).resolve().parent.parent / 'initial_homepage_images'

    for section, name, old_label, new_label in BANNERS:
        original = f'homepage/initial/{name}-banner.webp'
        filename = f'{name}-banner-desktop-v2.webp'
        destination = f'homepage/initial/{filename}'
        for item in items.filter(section__key=section, image=original):
            storage = item.image.storage
            if not storage.exists(destination):
                storage.save(destination, ContentFile((images / filename).read_bytes()))
            items.filter(pk=item.pk, image=original, link_label=old_label).update(link_label=new_label)
            items.filter(pk=item.pk, image=original).update(image=destination)


def restore_banners(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    items = HomeItem.objects.using(schema_editor.connection.alias)

    for section, name, old_label, new_label in BANNERS:
        revised = items.filter(section__key=section, image=f'homepage/initial/{name}-banner-desktop-v2.webp')
        revised.filter(link_label=new_label).update(link_label=old_label)
        revised.update(image=f'homepage/initial/{name}-banner.webp')


class Migration(migrations.Migration):
    dependencies = [('pages', '0008_featured_bestsellers_sections')]
    operations = [migrations.RunPython(replace_banners, restore_banners)]
