import re

from django.db import models


def split_paragraphs(text):
    """Paragraphs are separated by a blank line."""
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").replace("\r\n", "\n")) if p.strip()]


def split_lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


class StaticPage(models.Model):
    """One of the fixed text pages of the shop (about, contact, FAQ, terms, privacy).

    The set of pages is fixed: they are created by a migration and staff can only edit their text.
    """

    class Slug(models.TextChoices):
        ABOUT = "about", "درباره ما"
        CONTACT = "contact", "تماس با ما"
        FAQ = "faq", "سوالات متداول"
        TERMS = "terms", "قوانین و مقررات"
        PRIVACY = "privacy", "سیاست حفظ حریم خصوصی"

    slug = models.CharField("صفحه", max_length=20, choices=Slug, unique=True)
    title = models.CharField("عنوان صفحه", max_length=255)
    intro = models.TextField("متن ابتدای صفحه", blank=True, help_text="اختیاری؛ زیر عنوان نمایش داده می‌شود.")
    seo_title = models.CharField("عنوان سئو", max_length=255, blank=True, help_text="خالی بماند، عنوان صفحه استفاده می‌شود.")
    description = models.CharField("توضیح سئو", max_length=500, blank=True)
    updated_at = models.DateTimeField("آخرین ویرایش", auto_now=True)

    class Meta:
        verbose_name = "صفحه ثابت"
        verbose_name_plural = "صفحه‌های ثابت"
        ordering = ["id"]

    def __str__(self):
        return self.title


class PageSection(models.Model):
    """A block of a page: a heading with paragraphs and/or a bullet list. On the FAQ page, a section is one
    question (heading) with its answer (paragraphs)."""

    page = models.ForeignKey(StaticPage, on_delete=models.CASCADE, related_name="sections")
    sort_order = models.PositiveIntegerField("ترتیب", default=0)
    heading = models.CharField("عنوان", max_length=255, blank=True, help_text="در صفحه سوالات متداول: خود سوال")
    paragraphs = models.TextField(
        "متن", blank=True, help_text="پاراگراف‌ها را با یک خط خالی از هم جدا کنید. در صفحه سوالات متداول: پاسخ."
    )
    items = models.TextField("فهرست نقطه‌ای", blank=True, help_text="هر مورد در یک خط.")

    class Meta:
        verbose_name = "بخش"
        verbose_name_plural = "بخش‌ها"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.heading or f"بخش {self.pk}"


class ContactInfo(models.Model):
    """The shop's contact details (a single row): shown on the contact page and in the site footer."""

    phone = models.CharField("تلفن", max_length=40, blank=True, help_text="مثلاً ۰۲۱-۴۶۸۳۲۱۰۹")
    mobile = models.CharField("موبایل", max_length=40, blank=True)
    email = models.EmailField("ایمیل", blank=True)
    address = models.TextField("نشانی", blank=True)

    class Meta:
        verbose_name = "اطلاعات تماس"
        verbose_name_plural = "اطلاعات تماس"

    def __str__(self):
        return "اطلاعات تماس"

    @classmethod
    def load(cls):
        return cls.objects.first() or cls()


class SocialLink(models.Model):
    contact = models.ForeignKey(ContactInfo, on_delete=models.CASCADE, related_name="social_links")
    sort_order = models.PositiveIntegerField("ترتیب", default=0)
    label = models.CharField("شبکه", max_length=60, help_text="مثلاً اینستاگرام")
    url = models.URLField("نشانی پیوند", max_length=255)
    handle = models.CharField("شناسه", max_length=100, help_text="آنچه کنار نام شبکه نمایش داده می‌شود")

    class Meta:
        verbose_name = "شبکه اجتماعی"
        verbose_name_plural = "شبکه‌های اجتماعی"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.label
