from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.db import models

from core.image_storage import image_storage


def validate_home_link(value):
    # Only local storefront routes: reject protocol-relative URLs, backslashes and script schemes.
    if value and (not value.startswith('/') or value.startswith('//') or '\\' in value
                  or any(ord(char) < 32 for char in value) or urlsplit(value).netloc):
        raise ValidationError('پیوند باید مسیر داخلی سایت باشد؛ مثلاً /products یا /search?q=پولیش')


class HomePage(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    seo_title = models.CharField('عنوان سئو', max_length=255)
    seo_description = models.CharField('توضیح سئو', max_length=500)

    class Meta:
        verbose_name = 'تنظیمات صفحهٔ اول'
        verbose_name_plural = 'تنظیمات صفحهٔ اول'
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name='homepage_singleton')]

    def __str__(self):
        return 'صفحهٔ اول فروشگاه'


class HomeSection(models.Model):
    class Key(models.TextChoices):
        HERO = 'hero', 'اسلایدر اصلی'
        BENEFITS = 'benefits', 'مزیت‌های خرید'
        CATEGORIES = 'categories', 'معرفی دسته‌بندی‌ها'
        FEATURED = 'featured', 'محصولات منتخب'
        BESTSELLERS = 'bestsellers', 'پرفروش‌ترین‌ها'
        COLLECTIONS = 'collections', 'بنرهای تصویری'
        ROUTINE = 'routine', 'راهنمای انتخاب و مراقبت'
        BRANDS = 'brands', 'معرفی برندها'
        JOURNAL = 'journal', 'مجله'
        FAQ = 'faq', 'پرسش‌های متداول'
        CONSULTATION = 'consultation', 'مشاوره و تماس'

    key = models.CharField('بخش', max_length=20, choices=Key, unique=True)
    is_active = models.BooleanField('نمایش در سایت', default=True)
    eyebrow = models.CharField('متن بالای عنوان', max_length=255, blank=True)
    title = models.CharField('عنوان', max_length=255, blank=True)
    description = models.TextField('توضیح', blank=True)
    link_label = models.CharField('متن دکمه', max_length=120, blank=True)
    link_url = models.CharField('پیوند دکمه', max_length=500, blank=True, validators=[validate_home_link])
    secondary_link_label = models.CharField('متن دکمهٔ دوم', max_length=120, blank=True)
    secondary_link_url = models.CharField('پیوند دکمهٔ دوم', max_length=500, blank=True, validators=[validate_home_link])
    note = models.CharField('متن تکمیلی', max_length=255, blank=True)
    caption = models.CharField('زیرنویس تصویری', max_length=255, blank=True)

    class Meta:
        verbose_name = 'بخش صفحهٔ اول'
        verbose_name_plural = 'بخش‌های صفحهٔ اول'
        ordering = ['id']

    def __str__(self):
        return self.get_key_display()


class HomeItem(models.Model):
    class Icon(models.TextChoices):
        SEARCH = 'search', 'بررسی و انتخاب'
        PACKAGE = 'package', 'بسته و ارسال'
        CREDIT = 'credit', 'پرداخت'
        MESSAGE = 'message', 'گفت‌وگو'
        DROPLETS = 'droplets', 'شست‌وشو'
        SPARKLES = 'sparkles', 'درخشش'
        PAINT = 'paint', 'رنگ‌آمیزی'

    section = models.ForeignKey(HomeSection, verbose_name='بخش', related_name='items', on_delete=models.CASCADE)
    sort_order = models.PositiveIntegerField('ترتیب نمایش', default=0, help_text='عدد کوچک‌تر زودتر نمایش داده می‌شود.')
    is_active = models.BooleanField('نمایش در سایت', default=True)
    title = models.CharField('عنوان / سؤال', max_length=255)
    accent = models.CharField('ادامهٔ رنگی عنوان', max_length=255, blank=True)
    eyebrow = models.CharField('متن بالای عنوان', max_length=255, blank=True)
    description = models.TextField('توضیح / پاسخ', blank=True)
    badge = models.CharField('برچسب', max_length=255, blank=True)
    caption = models.CharField('عنوان روی تصویر', max_length=255, blank=True)
    note = models.CharField('متن تکمیلی', max_length=255, blank=True)
    link_label = models.CharField('متن دکمه', max_length=120, blank=True)
    link_url = models.CharField('پیوند دکمه', max_length=500, blank=True, validators=[validate_home_link])
    image = models.ImageField('تصویر', upload_to='homepage/', storage=image_storage, blank=True,
                              help_text='بنر: تصویر افقی ۱۵۳۶×۱۰۲۴؛ راهنمای مراقبت: تصویر مربع ۱۰۲۴×۱۰۲۴. فرمت WebP، JPEG یا PNG.')
    mobile_image = models.ImageField('تصویر موبایل', upload_to='homepage/', storage=image_storage, blank=True,
                                     help_text='اختیاری. اگر خالی باشد، تصویر دسکتاپ در موبایل هم نمایش داده می‌شود.')
    image_alt = models.CharField('توضیح تصویر', max_length=255, blank=True, help_text='شرح کوتاه تصویر برای دسترس‌پذیری.')
    icon = models.CharField('نماد', choices=Icon, max_length=20, blank=True)

    class Meta:
        verbose_name = 'آیتم صفحهٔ اول'
        verbose_name_plural = 'آیتم‌های صفحهٔ اول'
        ordering = ['sort_order', 'id']

    def __str__(self):
        if self.section.key == HomeSection.Key.HERO:
            return self.image_alt or f'اسلاید {self.sort_order}'
        return self.title


class HomeStep(models.Model):
    item = models.ForeignKey(HomeItem, verbose_name='راهنما', related_name='steps', on_delete=models.CASCADE)
    sort_order = models.PositiveIntegerField('ترتیب', default=0)
    title = models.CharField('عنوان مرحله', max_length=255)
    description = models.TextField('توضیح مرحله')
    link_url = models.CharField('پیوند مرحله', max_length=500, blank=True, validators=[validate_home_link])

    class Meta:
        verbose_name = 'مرحلهٔ راهنمای مراقبت'
        verbose_name_plural = 'مراحل راهنمای مراقبت'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.title
