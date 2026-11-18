from django.db import migrations, models

KEY_CHOICES = [
    ('hero', 'اسلایدر اصلی'), ('benefits', 'مزیت‌های خرید'), ('categories', 'معرفی دسته‌بندی‌ها'),
    ('featured', 'محصولات منتخب'), ('bestsellers', 'پرفروش‌ترین‌ها'), ('collections', 'بنرهای تصویری'),
    ('routine', 'راهنمای انتخاب و مراقبت'), ('brands', 'معرفی برندها'), ('journal', 'مجله'),
    ('faq', 'پرسش‌های متداول'), ('consultation', 'مشاوره و تماس'),
]

FEATURED_TEXT = {
    'eyebrow': 'انتخاب کارشناسان',
    'title': 'محصولات منتخب نوین‌کالر',
    'description': 'محصولاتی که تیم ما برای رنگ و مراقبت خودرو پیشنهاد می‌کند.',
}


def split_newest(apps, schema_editor):
    HomeSection = apps.get_model('pages', 'HomeSection')
    sections = HomeSection.objects.using(schema_editor.connection.alias)
    newest = sections.filter(key='newest').first()
    is_active = True
    if newest:
        is_active = newest.is_active
        # Keep wording the owner already changed; only the old seed text is replaced.
        if newest.title == 'تازه‌های نوین‌کالر':
            for field, value in FEATURED_TEXT.items():
                setattr(newest, field, value)
        newest.key = 'featured'
        newest.save()
    else:
        sections.create(key='featured', link_label='همه محصولات', link_url='/products', **FEATURED_TEXT)
    sections.get_or_create(key='bestsellers', defaults={
        'is_active': is_active, 'eyebrow': 'انتخاب مشتریان', 'title': 'پرفروش‌ترین‌ها',
        'description': 'محصولاتی که بیشتر از بقیه خریداری شده‌اند.',
        'link_label': 'همه محصولات', 'link_url': '/products'})


def merge_back(apps, schema_editor):
    sections = apps.get_model('pages', 'HomeSection').objects.using(schema_editor.connection.alias)
    sections.filter(key='bestsellers').delete()
    sections.filter(key='featured').update(key='newest')


class Migration(migrations.Migration):
    dependencies = [('pages', '0007_collection_banner_artwork')]
    operations = [
        migrations.AlterField(model_name='homesection', name='key',
                              field=models.CharField(choices=KEY_CHOICES, max_length=20, unique=True, verbose_name='بخش')),
        migrations.RunPython(split_newest, merge_back),
    ]
