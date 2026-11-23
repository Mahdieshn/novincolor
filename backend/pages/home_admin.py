from django import forms
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from .homepage import HomeItem, HomePage, HomeSection, HomeStep


def configure_item_form(form, key):
    labels = {
        'hero': {'link_url': 'پیوند بنر', 'image_alt': 'توضیح تصویر (برای دسترس‌پذیری)'},
        'routine': {'title': 'نام تب', 'caption': 'عنوان راهنما', 'description': 'توضیح راهنما', 'link_url': 'پیوند محصولات این راهنما'},
        'faq': {'title': 'سؤال', 'description': 'پاسخ'},
        'collections': {'title': 'عنوان بنر', 'badge': 'برچسب بالای بنر'},
    }
    for name, label in labels.get(key, {}).items():
        if name in form.base_fields:
            form.base_fields[name].label = label
    if key in ('hero', 'collections'):
        size = '۲۴۹۶×۱۲۷۶' if key == 'hero' else '۱۲۲۸×۷۰۰'
        if 'image' in form.base_fields:
            form.base_fields['image'].label = 'تصویر دسکتاپ'
            form.base_fields['image'].help_text = f'بنر کامل همراه نوشته‌ها، ترجیحاً {size} پیکسل. کل تصویر به پیوند بنر متصل است.'
        if 'mobile_image' in form.base_fields:
            form.base_fields['mobile_image'].help_text += f' اندازهٔ پیشنهادی {size} پیکسل است.'
    if key == 'collections' and 'title' in form.base_fields:
        form.base_fields['title'].widget = forms.Textarea(attrs={'rows': 2, 'cols': 60})
        for name in ('title', 'eyebrow', 'badge', 'link_label'):
            if name in form.base_fields:
                form.base_fields[name].help_text = 'اطلاعات و متن جایگزین بنر؛ برای تغییر نوشته‌های روی تصویر، فایل بنر را هم جایگزین کنید.'


def render_image_preview(image):
    if image:
        return format_html('<img src="{}" alt="" style="max-width:260px;max-height:150px;object-fit:contain;border-radius:8px">', image.url)
    return 'بدون تصویر'


class HomeStepInline(admin.StackedInline):
    model = HomeStep
    extra = 0


class HomeItemInline(admin.StackedInline):
    model = HomeItem
    extra = 0
    show_change_link = True
    readonly_fields = ('image_preview', 'mobile_image_preview')
    formfield_overrides = {models.TextField: {'widget': forms.Textarea(attrs={'rows': 3, 'cols': 75})}}

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        if obj:
            configure_item_form(formset.form, obj.key)
        return formset

    def get_fields(self, request, obj=None):
        banner_images = ['image', 'image_preview', 'mobile_image', 'mobile_image_preview', 'image_alt']
        if obj and obj.key == 'hero':
            return ['sort_order', 'is_active', *banner_images, 'link_url']
        base = ['sort_order', 'is_active', 'title']
        fields = {
            'benefits': ['description', 'link_url', 'icon'],
            'collections': ['eyebrow', 'badge', 'link_label', 'link_url', *banner_images],
            'routine': ['caption', 'description', 'link_url', 'icon', 'image', 'image_alt', 'image_preview'],
            'faq': ['description'],
        }
        return base + fields.get(obj.key if obj else '', [])

    @admin.display(description='پیش‌نمایش تصویر فعلی')
    def image_preview(self, obj):
        return render_image_preview(obj.image)

    @admin.display(description='پیش‌نمایش تصویر موبایل')
    def mobile_image_preview(self, obj):
        return render_image_preview(obj.mobile_image)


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
            return base + ['secondary_link_label', 'secondary_link_url']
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
        if obj and obj.key == 'featured':
            description += ' برای انتخاب محصولات این اسلایدر، در بخش محصولات گزینهٔ «محصول منتخب» را تیک بزنید.'
        if obj and obj.key == 'bestsellers':
            description += ' این اسلایدر از روی سفارش‌های پرداخت‌شده خودکار ساخته می‌شود. برای تبلیغ یک محصول، در بخش محصولات گزینهٔ «تبلیغ در پرفروش‌ترین‌ها» را تیک بزنید؛ این محصولات ابتدای لیست می‌آیند.'
        if obj and obj.key in ('categories', 'brands', 'featured', 'bestsellers', 'journal'):
            description += ' محتوای کارت‌ها و تصاویرشان از بخش محصولات، دسته‌ها، برندها و مقاله‌ها مدیریت می‌شود.'
        if obj and obj.key == 'hero':
            description = 'نوشته‌های اسلایدر داخل تصویر هستند. برای هر اسلاید می‌توانید تصویر دسکتاپ و تصویر موبایل را جداگانه بارگذاری کنید و توضیح تصویر، پیوند، ترتیب و وضعیت نمایش را تنظیم کنید. توضیح تصویر برای دسترس‌پذیری است.'
        if obj and obj.key == 'collections':
            description += ' نوشته‌های بنرها داخل تصویر هستند. برای هر بنر می‌توانید تصویر دسکتاپ و تصویر موبایل را جداگانه بارگذاری کنید. عنوان، توضیح تصویر و پیوند را هم متناسب با آن به‌روز کنید.'
        return [(None, {'fields': self.get_fields(request, obj), 'description': description})]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HomeItem)
class HomeItemAdmin(admin.ModelAdmin):
    # Items are created inside their section, and this detail screen edits guide steps.
    readonly_fields = ('section', *HomeItemInline.readonly_fields)
    image_preview = HomeItemInline.image_preview
    mobile_image_preview = HomeItemInline.mobile_image_preview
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
