from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline

from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("short_body", "user", "content_type", "content_object", "status", "created_at")
    list_filter = ("status", "content_type")
    search_fields = ("body", "user__phone")
    list_select_related = ("user", "content_type")
    raw_id_fields = ("user", "parent")
    date_hierarchy = "created_at"
    actions = ["approve", "reject"]

    @admin.display(description="نظر")
    def short_body(self, obj):
        return obj.body[:50]

    @admin.action(description="تأیید نظرهای انتخاب‌شده")
    def approve(self, request, queryset):
        queryset.update(status=Comment.Status.APPROVED)

    @admin.action(description="رد نظرهای انتخاب‌شده")
    def reject(self, request, queryset):
        queryset.update(status=Comment.Status.REJECTED)


class CommentInline(GenericTabularInline):
    """Reuse on ProductAdmin / PostAdmin to see an item's comments inside its own page."""

    model = Comment
    extra = 0
    fields = ("user", "body", "status")
    raw_id_fields = ("user",)
