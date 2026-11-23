from pathlib import Path

from django.core.files.base import ContentFile
from django.db import migrations, models


BANNERS = {
    'hero': ('hero-car', 'care-essentials', 'hero-paint'),
    'collections': ('collection-polish', 'collection-microfiber'),
}


def install_mobile_banners(apps, schema_editor):
    HomeItem = apps.get_model('pages', 'HomeItem')
    items = HomeItem.objects.using(schema_editor.connection.alias)
    images = Path(__file__).resolve().parent.parent / 'initial_homepage_images'
    storage = HomeItem._meta.get_field('mobile_image').storage

    for section, names in BANNERS.items():
        for name in names:
            desktop = f'homepage/initial/{name}-banner'
            matching_items = items.filter(
                section__key=section,
                image__in=(f'{desktop}.webp', f'{desktop}-desktop-v2.webp'),
                mobile_image='',
            )
            if not matching_items.exists():
                continue

            filename = f'{name}-mobile-v1.webp'
            destination = f'homepage/initial/{filename}'
            if not storage.exists(destination):
                destination = storage.save(destination, ContentFile((images / filename).read_bytes()))
            matching_items.update(mobile_image=destination)


class Migration(migrations.Migration):
    dependencies = [('pages', '0009_revise_homepage_banner_labels')]
    operations = [
        migrations.AddField(
            model_name='homeitem',
            name='mobile_image',
            field=models.ImageField(
                'تصویر موبایل',
                upload_to='homepage/%Y/%m/',
                blank=True,
                help_text='اختیاری. اگر خالی باشد، تصویر دسکتاپ در موبایل هم نمایش داده می‌شود.',
            ),
        ),
        migrations.RunPython(install_mobile_banners, migrations.RunPython.noop),
    ]
