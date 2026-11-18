from django.contrib import admin
from django.utils import timezone

from comments.admin import CommentInline

from .models import Post, PostCategory, Tag


@admin.register(PostCategory)
class PostCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "sort_order")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "author", "status", "published_at", "updated_at")
    list_filter = ("status", "category", "tags")
    search_fields = ("title", "slug", "excerpt")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tags",)
    list_select_related = ("category", "author")
    date_hierarchy = "published_at"
    actions = ["publish", "unpublish"]
    inlines = [CommentInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "status", "published_at")}),
        ("دسته‌بندی", {"fields": ("category", "tags", "author")}),
        ("محتوا", {"fields": ("excerpt", "content", "cover", "cover_alt")}),
        ("سئو", {"fields": ("seo_title", "seo_description")}),
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "author":
            kwargs["queryset"] = db_field.related_model.objects.filter(is_staff=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if obj.author_id is None:
            obj.author = request.user  # whoever writes the post is its author unless chosen otherwise
        super().save_model(request, obj, form, change)

    @admin.action(description="انتشار مقاله‌های انتخاب‌شده")
    def publish(self, request, queryset):
        queryset.filter(published_at__isnull=True).update(published_at=timezone.now())
        count = queryset.update(status=Post.Status.PUBLISHED)
        self.message_user(request, f"{count} مقاله منتشر شد.")

    @admin.action(description="بازگرداندن به پیش‌نویس")
    def unpublish(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=Post.Status.DRAFT)} مقاله به پیش‌نویس برگشت.")
