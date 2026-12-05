from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.utils import timezone
from django_ckeditor_5.fields import CKEditor5Field

from core.image_storage import image_storage

from .sanitize import clean_html


class PostCategory(models.Model):
    name = models.CharField("نام", max_length=200)
    slug = models.CharField("نامک", max_length=255, unique=True)
    sort_order = models.PositiveIntegerField("ترتیب", default=0)
    seo_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    seo_description = models.CharField("توضیح سئو", max_length=500, blank=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "دسته مقاله"
        verbose_name_plural = "دسته‌های مقاله"

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField("نام", max_length=100, unique=True)
    slug = models.CharField("نامک", max_length=255, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "برچسب"
        verbose_name_plural = "برچسب‌ها"

    def __str__(self):
        return self.name


class PostQuerySet(models.QuerySet):
    def published(self):
        """What the public sees: published posts whose publish time has come (so a post can be scheduled)."""
        return self.filter(status=Post.Status.PUBLISHED, published_at__lte=timezone.now())


class Post(models.Model):
    class Status(models.IntegerChoices):
        DRAFT = 0, "پیش‌نویس"
        PUBLISHED = 1, "منتشرشده"

    title = models.CharField("عنوان", max_length=255)
    slug = models.CharField("نامک", max_length=255, unique=True)
    excerpt = models.TextField("خلاصه", blank=True, help_text="چند خط برای لیست مقاله‌ها")
    # HTML written in the CKEditor 5 editor (images can be uploaded into the text). Cleaned in save().
    content = CKEditor5Field("متن مقاله", config_name="post")
    cover = models.ImageField("تصویر شاخص", upload_to="posts/", storage=image_storage, blank=True)
    cover_alt = models.CharField("متن جایگزین تصویر", max_length=255, blank=True)
    category = models.ForeignKey(
        PostCategory, verbose_name="دسته", null=True, blank=True, on_delete=models.SET_NULL, related_name="posts"
    )
    tags = models.ManyToManyField(Tag, verbose_name="برچسب‌ها", blank=True, related_name="posts")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="نویسنده",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="posts",
    )
    status = models.PositiveSmallIntegerField("وضعیت", choices=Status, default=Status.DRAFT)
    published_at = models.DateTimeField(
        "زمان انتشار",
        null=True,
        blank=True,
        help_text="خالی بماند، هنگام انتشار همان لحظه ثبت می‌شود. زمان آینده یعنی انتشار زمان‌بندی‌شده.",
    )
    seo_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    seo_description = models.CharField("توضیح سئو", max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    comments = GenericRelation("comments.Comment")

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-id"]
        verbose_name = "مقاله"
        verbose_name_plural = "مقاله‌ها"
        indexes = [models.Index(fields=["status", "published_at"])]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.content = clean_html(self.content)
        if self.status == self.Status.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)
