from django import forms
from django.contrib import admin
from django.db import models

from .models import ContactInfo, SocialLink, StaticPage
from . import home_admin  # noqa: F401


@admin.register(StaticPage)
class StaticPageAdmin(admin.ModelAdmin):
    formfield_overrides = {models.TextField: {"widget": forms.Textarea(attrs={"rows": 25, "style": "width: 95%; line-height: 1.9"})}}
    list_display = ("title", "slug", "updated_at")
    readonly_fields = ("slug", "updated_at")
    fieldsets = (
        (None, {"fields": ("slug", "title", "intro", "body")}),
        ("سئو", {"fields": ("seo_title", "description")}),
    )
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class SocialLinkInline(admin.TabularInline):
    model = SocialLink
    extra = 0


@admin.register(ContactInfo)
class ContactInfoAdmin(admin.ModelAdmin):
    inlines = [SocialLinkInline]

    def has_add_permission(self, request):
        return not ContactInfo.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
