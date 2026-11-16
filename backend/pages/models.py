from django.db import models

from .homepage import HomeItem, HomePage, HomeSection, HomeStep  # noqa: F401


def parse_body(text):
    """Turn the page text written in the admin into sections.

    A line starting with `## ` begins a section (on the FAQ page: a question). A line starting with `- ` is a
    bullet. Any other lines are paragraphs, separated by a blank line. Text before the first `##` is a section
    without a heading.
    """
    sections = []
    current = None
    para = []

    def flush():
        if para and current is not None:
            current["paragraphs"].append("\n".join(para))
        para.clear()

    def start(heading=""):
        nonlocal current
        flush()
        current = {"heading": heading, "paragraphs": [], "items": []}
        sections.append(current)

    for raw in (text or "").replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if line.startswith("## "):
            start(line[3:].strip())
        elif not line:
            flush()
        elif line.startswith("- "):
            flush()
            if current is None:
                start()
            current["items"].append(line[2:].strip())
        else:
            if current is None:
                start()
            para.append(line)
    flush()
    return sections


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
    body = models.TextField(
        "متن صفحه",
        blank=True,
        help_text="عنوان هر بخش را با ## شروع کنید (در سوالات متداول: خود سوال و زیر آن پاسخ). "
        "پاراگراف‌ها را با یک خط خالی جدا کنید. هر مورد فهرست نقطه‌ای را در یک خط با - شروع کنید.",
    )
    updated_at = models.DateTimeField("آخرین ویرایش", auto_now=True)

    class Meta:
        verbose_name = "صفحه ثابت"
        verbose_name_plural = "صفحه‌های ثابت"
        ordering = ["id"]

    def __str__(self):
        return self.title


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
