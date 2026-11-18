from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class CommentQuerySet(models.QuerySet):
    def approved(self):
        """What the public sees."""
        return self.filter(status=Comment.Status.APPROVED)

    def for_object(self, obj):
        return self.filter(content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk)


class Comment(models.Model):
    """One comment table for everything commentable (Product, Post, ...), via a polymorphic ("morph") relation.

    A model becomes commentable by adding `comments = GenericRelation("comments.Comment")`.
    """

    class Status(models.IntegerChoices):
        PENDING = 0, "در انتظار تأیید"
        APPROVED = 1, "تأییدشده"
        REJECTED = 2, "ردشده"

    content_type = models.ForeignKey(ContentType, verbose_name="نوع", on_delete=models.CASCADE, related_name="+")
    object_id = models.PositiveBigIntegerField("شناسه")
    content_object = GenericForeignKey("content_type", "object_id")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="کاربر",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="comments",
    )
    parent = models.ForeignKey(
        "self", verbose_name="پاسخ به", null=True, blank=True, on_delete=models.CASCADE, related_name="replies"
    )
    body = models.TextField("متن نظر")
    status = models.PositiveSmallIntegerField("وضعیت", choices=Status, default=Status.PENDING)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CommentQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "نظر"
        verbose_name_plural = "نظرات"
        indexes = [models.Index(fields=["content_type", "object_id", "status"])]

    def __str__(self):
        return f"{self.body[:40]}"
