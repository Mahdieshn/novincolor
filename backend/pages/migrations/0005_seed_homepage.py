from pathlib import Path

from django.core.files.base import ContentFile
from django.db import migrations


CONTENT = {'seo_title': 'فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو',
 'seo_description': 'خرید آنلاین اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو از نوین\u200cکالر.',
 'sections': [{'key': 'hero',
               'eyebrow': '',
               'title': '',
               'description': '',
               'link_label': '',
               'link_url': '',
               'items': [{'title': 'درخشش اتفاقی نیست؛',
                          'accent': 'انتخاب شماست.',
                          'eyebrow': 'برای آن\u200cهایی که به جزئیات اهمیت می\u200cدهند',
                          'description': 'از اولین لایهٔ رنگ تا آخرین دستمال پولیش؛ همه\u200cچیز برای خودرویی که '
                                         'نگاه\u200cها را به خودش برمی\u200cگرداند.',
                          'link_label': 'دنیای محصولات را ببینید',
                          'link_url': '/products',
                          'image': 'hero-car.webp',
                          'image_alt': 'انعکاس نور روی بدنهٔ زرشکی و براق خودرو',
                          'caption': 'زیبایی در هر جزئیات',
                          'note': 'رنگ، پولیش و مراقبت خودرو'},
                         {'title': 'حس خوبِ یک',
                          'accent': 'خودروی همیشه تمیز.',
                          'eyebrow': 'مراقبت حرفه\u200cای، در دست\u200cهای شما',
                          'description': 'شوینده\u200cها، دستمال\u200cها و ابزارهای کاربردی را کشف کنید؛ برای '
                                         'مراقبتی که از بدنه شروع می\u200cشود و به جزئیات می\u200cرسد.',
                          'link_label': 'کشف محصولات نظافت',
                          'link_url': '/search?q=نظافت',
                          'image': 'care-essentials.webp',
                          'image_alt': 'لوازم مراقبت خودرو، حوله میکروفایبر و پد پولیش',
                          'caption': 'روتین تازهٔ خودروی شما',
                          'note': 'نظافت، نگهداری و محافظت'},
                         {'title': 'به رنگ دلخواه،',
                          'accent': 'به سبک خودتان.',
                          'eyebrow': 'یک قدم نزدیک\u200cتر به نتیجهٔ دلخواه',
                          'description': 'برای ترمیم\u200cهای کوچک و تغییرهای چشم\u200cگیر، از بین اسپری\u200cهای '
                                         'رنگ و لوازم آماده\u200cسازی، انتخاب مناسب خودتان را پیدا کنید.',
                          'link_label': 'جستجوی اسپری رنگ',
                          'link_url': '/search?q=اسپری',
                          'image': 'hero-paint.webp',
                          'image_alt': 'اسپری\u200cهای رنگ و نمونه\u200cهای رنگ متالیک در کارگاه رنگ\u200cآمیزی',
                          'caption': 'شروع یک تغییر خوش\u200cرنگ',
                          'note': 'آماده\u200cسازی، رنگ و پرداخت'}],
               'secondary_link_label': 'راهنمای انتخاب',
               'secondary_link_url': '/#care-routine',
               'note': 'یک انتخاب کوچک، یک تفاوت دیدنی',
               'caption': 'THE DETAIL MAKES THE DIFFERENCE'},
              {'key': 'benefits',
               'eyebrow': '',
               'title': '',
               'description': '',
               'link_label': '',
               'link_url': '',
               'items': [{'title': 'انتخاب با آگاهی',
                          'description': 'مشخصات و قیمت، روشن و در دسترس',
                          'link_url': '/products',
                          'icon': 'search'},
                         {'title': 'پیگیری آسان سفارش',
                          'description': 'از ثبت سفارش تا رسیدن به دست شما',
                          'link_url': '/account/orders',
                          'icon': 'package'},
                         {'title': 'خرید آنلاین، خیال آسوده',
                          'description': 'پرداخت از طریق درگاه بانکی',
                          'link_url': '/faq',
                          'icon': 'credit'},
                         {'title': 'در انتخاب تنها نیستید',
                          'description': 'برای پرسش\u200cهایتان با ما در ارتباط باشید',
                          'link_url': '/contact-us',
                          'icon': 'message'}]},
              {'key': 'categories',
               'eyebrow': 'هر نیاز، یک انتخاب مناسب',
               'title': 'از کجا شروع کنیم؟',
               'description': 'همه\u200cچیز برای رنگ، زیبایی و مراقبت از خودروی شما.',
               'link_label': 'همهٔ محصولات',
               'link_url': '/products',
               'items': []},
              {'key': 'newest',
               'eyebrow': 'همین حالا در فروشگاه',
               'title': 'تازه\u200cهای نوین\u200cکالر',
               'description': 'انتخاب\u200cهای تازه برای درخشش هر روز شما.',
               'link_label': 'همه محصولات',
               'link_url': '/products',
               'items': []},
              {'key': 'collections',
               'eyebrow': '',
               'title': 'مجموعه\u200cهای منتخب',
               'description': '',
               'link_label': '',
               'link_url': '',
               'items': [{'title': 'یک سطح تازه\nاز درخشش.',
                          'eyebrow': 'وقت دوباره درخشیدن است',
                          'badge': 'جزئیات، تفاوت می\u200cسازند',
                          'link_label': 'کشف پولیش\u200cها و واکس\u200cها',
                          'link_url': '/search?q=پولیش',
                          'image': 'collection-polish.webp',
                          'image_alt': 'دستگاه پولیش با پد نارنجی روی بدنهٔ براق خودرو'},
                         {'title': 'برای آخرین\nلمسِ تمیزی.',
                          'eyebrow': 'مراقبت خوب، ابزار خوب می\u200cخواهد',
                          'badge': 'همراهان کوچک، نتیجه\u200cهای بزرگ',
                          'link_label': 'دیدن دستمال\u200cهای میکروفایبر',
                          'link_url': '/search?q=میکروفایبر',
                          'image': 'collection-microfiber.webp',
                          'image_alt': 'بافت نرم حوله\u200cهای میکروفایبر نارنجی و کرم روی سطح روشن'}]},
              {'key': 'routine',
               'eyebrow': 'یک راه ساده برای انتخاب بهتر',
               'title': 'خودروی شما، چه چیزی نیاز دارد؟',
               'description': 'از نیازتان شروع کنید؛ قدم\u200cبه\u200cقدم به انتخاب مناسب برسید.',
               'link_label': 'محصولات این روتین',
               'link_url': '',
               'items': [{'title': 'شست\u200cوشو و نظافت',
                          'caption': 'تمیزی، نقطهٔ شروع زیبایی است.',
                          'description': 'یک روتین ساده و منظم، از انباشته شدن آلودگی جلوگیری می\u200cکند. با '
                                         'ابزار مناسب شروع کنید و همیشه دستور مصرف محصول را بخوانید.',
                          'link_url': '/search?q=نظافت',
                          'icon': 'droplets',
                          'image': 'routine-wash.webp',
                          'image_alt': 'شست\u200cوشوی بدنهٔ خودرو با دستکش مخصوص و کف شوینده',
                          'steps': [{'title': 'شویندهٔ مناسب را پیدا کنید',
                                     'description': 'محصول را متناسب با سطح بدنه، شیشه یا کابین انتخاب کنید.',
                                     'link_url': '/search?q=شوینده'},
                                    {'title': 'با ملایمت تمیز کنید',
                                     'description': 'از ابزار تمیز و دستمال مناسب استفاده کنید تا آلودگی روی سطح '
                                                    'کشیده نشود.',
                                     'link_url': '/search?q=نظافت'},
                                    {'title': 'خشک\u200cکردن را فراموش نکنید',
                                     'description': 'با یک دستمال میکروفایبر تمیز، رطوبت باقی\u200cمانده را جمع '
                                                    'کنید.',
                                     'link_url': '/search?q=میکروفایبر'}]},
                         {'title': 'پولیش و درخشش',
                          'caption': 'درخشش بیشتر، با انتخاب دقیق\u200cتر.',
                          'description': 'پولیش و واکس کاربرد یکسانی ندارند. ابتدا وضعیت رنگ را بررسی کنید و '
                                         'محصولی متناسب با نیاز سطح و تجربهٔ خودتان انتخاب کنید.',
                          'link_url': '/search?q=پولیش',
                          'icon': 'sparkles',
                          'image': 'routine-polish.webp',
                          'image_alt': 'اجرای واکس روی بدنهٔ خودرو با پد نرم دستی',
                          'steps': [{'title': 'اول، سطح را آماده کنید',
                                     'description': 'سطح باید تمیز، خشک و خنک باشد؛ زیر نور مستقیم آفتاب کار '
                                                    'نکنید.',
                                     'link_url': '/search?q=شوینده'},
                                    {'title': 'پولیش مناسب را انتخاب کنید',
                                     'description': 'میزان زبری و روش استفادهٔ محصول را پیش از خرید بررسی کنید.',
                                     'link_url': '/search?q=پولیش'},
                                    {'title': 'درخشش را حفظ کنید',
                                     'description': 'برای مرحلهٔ محافظت، واکس سازگار با سطح و توصیهٔ سازنده را '
                                                    'بررسی کنید.',
                                     'link_url': '/search?q=واکس'}]},
                         {'title': 'رنگ و ترمیم',
                          'caption': 'تغییر خوب، با آماده\u200cسازی شروع می\u200cشود.',
                          'description': 'نتیجهٔ رنگ\u200cآمیزی به جنس سطح، آماده\u200cسازی و رعایت روش مصرف '
                                         'وابسته است. برای تطبیق دقیق رنگ خودرو، پیش از خرید مشورت کنید.',
                          'link_url': '/search?q=اسپری',
                          'icon': 'paint',
                          'image': 'routine-paint.webp',
                          'image_alt': 'آماده\u200cسازی سطح برای رنگ\u200cآمیزی با سنباده و پوشاندن لبه\u200cها',
                          'steps': [{'title': 'سطح و رنگ را بشناسید',
                                     'description': 'سازگاری رنگ با جنس سطح و کد رنگ موردنیاز را بررسی کنید.',
                                     'link_url': '/search?q=رنگ'},
                                    {'title': 'وسایل آماده\u200cسازی را بردارید',
                                     'description': 'سنباده و لوازم پوشاندن بخش\u200cهای اطراف را متناسب با کار '
                                                    'انتخاب کنید.',
                                     'link_url': '/search?q=سنباده'},
                                    {'title': 'طبق راهنمای محصول اجرا کنید',
                                     'description': 'تهویه، فاصلهٔ پاشش و زمان خشک\u200cشدن درج\u200cشده روی '
                                                    'محصول را رعایت کنید.',
                                     'link_url': '/search?q=اسپری'}]}],
               'note': 'مراقبت بهتر، با انتخاب آگاهانه'},
              {'key': 'brands',
               'eyebrow': 'نام\u200cهایی برای انتخاب شما',
               'title': 'از برند موردعلاقه\u200cتان خرید کنید',
               'description': '',
               'link_label': 'مشاهدهٔ محصولات',
               'link_url': '/products',
               'items': []},
              {'key': 'journal',
               'eyebrow': 'THE JOURNAL / مجله',
               'title': 'بیشتر بدانید، بهتر مراقبت کنید.',
               'description': 'ایده\u200cها و راهنماهایی برای همراهی با شما.',
               'link_label': 'رفتن به مجله',
               'link_url': '/blog',
               'items': []},
              {'key': 'faq',
               'eyebrow': 'پیش از خرید، بیشتر بدانید',
               'title': 'شاید سؤال شما هم باشد.',
               'description': 'انتخاب درست از یک سؤال خوب شروع می\u200cشود. پاسخ چند سؤال پرکاربرد را اینجا '
                              'بخوانید.',
               'link_label': 'همهٔ پرسش\u200cهای متداول',
               'link_url': '/faq',
               'items': [{'title': 'برای شروع مراقبت از خودرو چه محصولاتی لازم دارم؟',
                          'description': 'برای یک روتین ساده، از شویندهٔ مناسب سطح و دستمال میکروفایبر شروع کنید. '
                                         'سپس بر اساس نیاز بدنه یا فضای داخلی، محصولات محافظتی را اضافه کنید. بخش '
                                         '«خودروی شما، چه چیزی نیاز دارد؟» در همین صفحه، نقطهٔ خوبی برای شروع '
                                         'است.'},
                         {'title': 'تفاوت پولیش و واکس چیست؟',
                          'description': 'پولیش معمولاً برای اصلاح سطح و کاهش عیب\u200cهای ظاهری رنگ استفاده '
                                         'می\u200cشود؛ واکس بیشتر برای ایجاد یک لایهٔ محافظ و افزایش جلوهٔ سطح '
                                         'است. کاربرد دقیق، روش اجرا و سازگاری را در توضیحات هر محصول بررسی '
                                         'کنید.'},
                         {'title': 'چطور رنگ مناسب خودرو را انتخاب کنم؟',
                          'description': 'تصویر روی نمایشگر برای تطبیق دقیق رنگ کافی نیست. کد رنگ خودرو، جنس سطح '
                                         'و نوع محصول را بررسی کنید و اگر دربارهٔ تطبیق رنگ تردید دارید، پیش از '
                                         'ثبت سفارش از طریق صفحهٔ تماس با ما مشورت کنید.'},
                         {'title': 'از کجا وضعیت سفارشم را ببینم؟',
                          'description': 'پس از ورود با شماره\u200cای که سفارش را با آن ثبت کرده\u200cاید، در '
                                         'حساب کاربری وارد بخش سفارش\u200cها شوید. جزئیات و وضعیت سفارش و در صورت '
                                         'ثبت، کد رهگیری ارسال در همان بخش نمایش داده می\u200cشود.'}]},
              {'key': 'consultation',
               'eyebrow': 'از انتخاب تا مراقبت، کنارتان هستیم',
               'title': 'هنوز برای انتخاب مطمئن نیستید؟',
               'description': 'نیازتان را با ما در میان بگذارید؛ با آگاهی بیشتری خرید کنید.',
               'link_label': 'گفت\u200cوگو با نوین\u200cکالر',
               'link_url': '/contact-us',
               'items': [],
               'secondary_link_label': 'بیشتر با ما آشنا شوید',
               'secondary_link_url': '/about-us'}]}


def seed_homepage(apps, schema_editor):
    alias = schema_editor.connection.alias
    HomePage = apps.get_model('pages', 'HomePage')
    HomeSection = apps.get_model('pages', 'HomeSection')
    HomeItem = apps.get_model('pages', 'HomeItem')
    HomeStep = apps.get_model('pages', 'HomeStep')
    HomePage.objects.using(alias).get_or_create(pk=1, defaults={
        'seo_title': CONTENT['seo_title'], 'seo_description': CONTENT['seo_description'],
    })
    for section_data in CONTENT['sections']:
        fields = {key: value for key, value in section_data.items() if key != 'items'}
        section, created = HomeSection.objects.using(alias).get_or_create(key=fields.pop('key'), defaults=fields)
        if not created:
            continue  # Never replace business-owner edits on a repeated migration.
        for index, item_data in enumerate(section_data['items']):
            fields = {key: value for key, value in item_data.items() if key not in ('image', 'steps')}
            item = HomeItem(section=section, sort_order=index, **fields)
            filename = item_data.get('image')
            if filename:
                source = Path(__file__).resolve().parents[1] / 'initial_homepage_images' / filename
                # Keep bootstrap assets alongside this migration for fresh installations.
                storage = item.image.storage
                target = 'homepage/initial/' + filename
                if not storage.exists(target):
                    target = storage.save(target, ContentFile(source.read_bytes()))
                item.image.name = target
            item.save(using=alias)
            for step_index, step in enumerate(item_data.get('steps', [])):
                HomeStep.objects.using(alias).create(item=item, sort_order=step_index, **step)


class Migration(migrations.Migration):
    dependencies = [('pages', '0004_homesection_homepage_homeitem_homestep')]
    operations = [migrations.RunPython(seed_homepage, migrations.RunPython.noop)]
