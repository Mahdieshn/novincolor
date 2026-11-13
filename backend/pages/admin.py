from django.contrib import admin

from .models import ContactInfo, PageSection, SocialLink, StaticPage


class PageSectionInline(admin.StackedInline):
    model = PageSection
    extra = 0
    fields = ("sort_order", "heading", "paragraphs", "items")


@admin.register(StaticPage)
class StaticPageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "updated_at")
    readonly_fields = ("slug", "updated_at")
    fieldsets = (
        (None, {"fields": ("slug", "title", "intro")}),
        ("سئو", {"fields": ("seo_title", "description")}),
    )
    inlines = [PageSectionInline]

    def get_inlines(self, request, obj):
        # The contact page has no text sections: its details are edited under "اطلاعات تماس".
        return [] if obj and obj.slug == StaticPage.Slug.CONTACT else self.inlines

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
