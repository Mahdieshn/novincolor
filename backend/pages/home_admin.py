from django import forms
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from .homepage import HomeItem, HomePage, HomeSection, HomeStep


def configure_item_form(form, key):
    labels = {
        'hero': {'title': 'خط اول عنوان اسلاید', 'accent': 'خط دوم و رنگی عنوان', 'caption': 'عنوان کنار تصویر', 'note': 'زیرعنوان کنار تصویر'},
        'routine': {'title': 'نام تب', 'caption': 'عنوان راهنما', 'description': 'توضیح راهنما', 'link_url': 'پیوند محصولات این راهنما'},
        'faq': {'title': 'سؤال', 'description': 'پاسخ'},
        'collections': {'title': 'عنوان بنر', 'badge': 'برچسب بالای بنر'},
    }
    for name, label in labels.get(key, {}).items():
        if name in form.base_fields:
            form.base_fields[name].label = label
    if key == 'hero':
        for name in ('title', 'accent', 'eyebrow', 'description', 'caption', 'note'):
            if name in form.base_fields:
                form.base_fields[name].help_text = 'متن جایگزین و اطلاعات اسلاید؛ برای تغییر نوشته‌های قابل مشاهده، تصویر بنر را هم جایگزین کنید.'
        if 'image' in form.base_fields:
            form.base_fields['image'].help_text = 'بنر کامل همراه نوشته‌ها و طراحی نهایی، ترجیحاً ۲۴۹۶×۱۲۷۶ پیکسل. تصویر در موبایل بدون برش نمایش داده می‌شود. کل بنر به پیوند دکمه متصل است.'
    if key == 'collections' and 'title' in form.base_fields:
        form.base_fields['title'].widget = forms.Textarea(attrs={'rows': 2, 'cols': 60})
        for name in ('title', 'eyebrow', 'badge', 'link_label'):
            if name in form.base_fields:
                form.base_fields[name].help_text = 'اطلاعات و متن جایگزین بنر؛ برای تغییر نوشته‌های روی تصویر، فایل بنر را هم جایگزین کنید.'
        if 'image' in form.base_fields:
            form.base_fields['image'].help_text = 'بنر کامل همراه نوشته‌ها و طراحی نهایی، ترجیحاً ۱۲۲۸×۷۰۰ پیکسل. در موبایل بدون برش نمایش داده می‌شود و کل تصویر به پیوند بنر متصل است.'


class HomeStepInline(admin.StackedInline):
    model = HomeStep
    extra = 0


class HomeItemInline(admin.StackedInline):
    model = HomeItem
    extra = 0
    show_change_link = True
    readonly_fields = ('image_preview',)
    formfield_overrides = {models.TextField: {'widget': forms.Textarea(attrs={'rows': 3, 'cols': 75})}}

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        if obj:
            configure_item_form(formset.form, obj.key)
        return formset

    def get_fields(self, request, obj=None):
        base = ['sort_order', 'is_active', 'title']
        fields = {
            'hero': ['accent', 'eyebrow', 'description', 'caption', 'note', 'link_label', 'link_url', 'image', 'image_alt', 'image_preview'],
            'benefits': ['description', 'link_url', 'icon'],
            'collections': ['eyebrow', 'badge', 'link_label', 'link_url', 'image', 'image_alt', 'image_preview'],
            'routine': ['caption', 'description', 'link_url', 'icon', 'image', 'image_alt', 'image_preview'],
            'faq': ['description'],
        }
        return base + fields.get(obj.key if obj else '', [])

    @admin.display(description='پیش‌نمایش تصویر فعلی')
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" alt="" style="max-width:260px;max-height:150px;object-fit:contain;border-radius:8px">', obj.image.url)
        return 'بدون تصویر'


@admin.register(HomePage)
class HomePageAdmin(admin.ModelAdmin):
    fields = ('seo_title', 'seo_description', 'section_links')
    readonly_fields = ('section_links',)

    @admin.display(description='ویرایش محتوای صفحهٔ اول')
    def section_links(self, obj):
        return format_html_join('', '<p><a href="{}">{}</a></p>', (
            (reverse('admin:pages_homesection_change', args=[section.pk]), str(section))
            for section in HomeSection.objects.all()
        ))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HomeSection)
class HomeSectionAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'title', 'is_active')
    list_editable = ('is_active',)
    readonly_fields = ('key',)
    formfield_overrides = {models.TextField: {'widget': forms.Textarea(attrs={'rows': 4, 'cols': 75})}}

    def get_fields(self, request, obj=None):
        base = ['key', 'is_active']
        if obj and obj.key == 'benefits':
            return base
        if obj and obj.key == 'collections':
            return base + ['title']
        if obj and obj.key == 'hero':
            return base + ['secondary_link_label', 'secondary_link_url', 'note', 'caption']
        fields = base + ['eyebrow', 'title', 'description', 'link_label', 'link_url']
        if obj and obj.key == 'routine':
            fields += ['note']
        if obj and obj.key == 'consultation':
            fields += ['secondary_link_label', 'secondary_link_url']
        return fields

    def get_inlines(self, request, obj=None):
        return [HomeItemInline] if obj and obj.key in ('hero', 'benefits', 'collections', 'routine', 'faq') else []

    def get_fieldsets(self, request, obj=None):
        description = 'متن‌ها و پیوندها را ویرایش کنید و ذخیره را بزنید. برای حذف موقت یک بخش، گزینهٔ نمایش در سایت را بردارید.'
        if obj and obj.key == 'routine':
            description += ' برای ویرایش مراحل هر راهنما، روی پیوند «تغییر» کنار همان آیتم کلیک کنید.'
        if obj and obj.key in ('categories', 'brands', 'newest', 'journal'):
            description += ' محتوای کارت‌ها و تصاویرشان از بخش محصولات، دسته‌ها، برندها و مقاله‌ها مدیریت می‌شود.'
        if obj and obj.key == 'hero':
            description += ' نوشته‌های اسلایدر داخل تصویر بنر هستند؛ تغییر متن‌ها در این فرم، نوشته‌های روی تصویر را تغییر نمی‌دهد. برای تغییر ظاهر، بنر جدید بارگذاری کنید.'
        if obj and obj.key == 'collections':
            description += ' نوشته‌های بنرها داخل تصویر هستند. برای تغییر ظاهر یا نوشته‌های روی بنر، تصویر کامل جدید بارگذاری کنید. عنوان، توضیح تصویر و پیوند را هم متناسب با آن به‌روز کنید.'
        return [(None, {'fields': self.get_fields(request, obj), 'description': description})]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HomeItem)
class HomeItemAdmin(admin.ModelAdmin):
    # Items are created inside their section, and this detail screen edits guide steps.
    readonly_fields = ('section', 'image_preview')
    image_preview = HomeItemInline.image_preview
    formfield_overrides = HomeItemInline.formfield_overrides

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if obj:
            configure_item_form(form, obj.section.key)
        return form

    def get_fields(self, request, obj=None):
        return ['section'] + HomeItemInline.get_fields(self, request, obj.section if obj else None)

    def get_inlines(self, request, obj=None):
        return [HomeStepInline] if obj and obj.section.key == 'routine' else []

    def has_add_permission(self, request):
        return False

    def get_model_perms(self, request):
        return {}  # Reach detail pages through the section's «ویرایش» link.
