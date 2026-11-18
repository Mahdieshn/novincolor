from django.contrib import admin
from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import HttpResponseNotAllowed, JsonResponse
from django.utils.html import format_html
from django.urls import path, reverse

from comments.admin import CommentInline
from .models import Brand, Category, Product, ProductImage
from .widgets import CategoryIconInput
from .icons import ensure_icon, normalize_icon_name, stored_icon_url


class SortableAdminMixin:
    """Drag-and-drop ordering on the changelist; pair it with list_editable = ("sort_order",) for quick edits.

    The model needs `sort_order` and `Meta.ordering` starting with it. Dropping rows posts the visible row order
    to `reorder/`: those rows trade places among the slots they occupied and the whole table is renumbered 1..n.
    """

    class Media:
        css = {"all": ("catalog/admin-sort.css",)}
        js = ("catalog/admin-sort.js",)

    @admin.display(description="جابه‌جایی")
    def drag_handle(self, obj):
        return format_html('<span class="sort-handle" data-id="{}" title="بکشید و جابه‌جا کنید"></span>', obj.pk)

    def get_list_display(self, request):
        return ("drag_handle", *super().get_list_display(request))

    def get_list_display_links(self, request, list_display):
        links = super().get_list_display_links(request, list_display)
        return tuple(name for name in links if name != "drag_handle") or (list_display[1],)

    def get_urls(self):
        return [path("reorder/", self.admin_site.admin_view(self.reorder))] + super().get_urls()

    def reorder(self, request):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        if not self.has_change_permission(request):
            raise PermissionDenied
        try:
            moved = [int(i) for i in request.POST.getlist("ids")]
        except ValueError:
            return JsonResponse({"error": "invalid ids"}, status=400)
        with transaction.atomic():
            objects = list(self.model._default_manager.select_for_update().order_by("sort_order", "name", "pk"))
            moved_set = set(moved)
            by_pk = {o.pk: o for o in objects}
            if len(moved_set) != len(moved) or not moved_set <= by_pk.keys():
                return JsonResponse({"error": "unknown ids"}, status=400)
            queue = iter([by_pk[pk] for pk in moved])
            ordered = [next(queue) if o.pk in moved_set else o for o in objects]
            for position, obj in enumerate(ordered, start=1):
                obj.sort_order = position
            self.model._default_manager.bulk_update(ordered, ["sort_order"])
        return JsonResponse({str(o.pk): o.sort_order for o in ordered})


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = "__all__"
        widgets = {"icon": CategoryIconInput}

    def clean_icon(self):
        name = self.cleaned_data.get("icon", "")
        if name:
            name = normalize_icon_name(name)
            ensure_icon(name)
        return name


@admin.register(Category)
class CategoryAdmin(SortableAdminMixin, admin.ModelAdmin):
    form = CategoryAdminForm
    list_display = ("name", "slug", "sort_order")
    list_editable = ("sort_order",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

    def get_urls(self):
        return [path("fetch-icon/", self.admin_site.admin_view(self.fetch_icon), name="catalog_category_fetch_icon")] + super().get_urls()

    def fetch_icon(self, request):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        if not (self.has_add_permission(request) or self.has_change_permission(request)):
            raise PermissionDenied
        try:
            name = normalize_icon_name(request.POST.get("name", ""))
            url = ensure_icon(name)
        except ValidationError as exc:
            return JsonResponse({"error": " ".join(exc.messages)}, status=400)
        return JsonResponse({"name": name, "url": url})

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        widget = form.base_fields["icon"].widget
        widget.attrs.update({
            "data-fetch-url": reverse("admin:catalog_category_fetch_icon"),
            "data-preview-url": stored_icon_url(obj.icon) if obj and obj.icon else "",
            "dir": "ltr", "placeholder": "spray-can", "autocomplete": "off",
        })
        return form


@admin.register(Brand)
class BrandAdmin(SortableAdminMixin, admin.ModelAdmin):
    list_display = ("name", "slug", "sort_order")
    list_editable = ("sort_order",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "price", "sale_price", "stock", "brand", "status", "is_featured", "is_bestseller_pinned")
    list_filter = ("status", "is_featured", "is_bestseller_pinned", "brand", "categories")
    search_fields = ("name", "slug", "sku", "barcode", "search_keywords")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("categories",)
    list_select_related = ("brand",)
    list_editable = ("stock", "price", "sale_price", "is_featured", "is_bestseller_pinned")
    actions = ["activate", "deactivate", "feature", "unfeature", "pin_bestseller", "unpin_bestseller"]
    inlines = [ProductImageInline, CommentInline]
    fieldsets = (
        (None, {"fields": ("name", "slug", "status", "is_featured", "is_bestseller_pinned", "sort_order")}),
        ("قیمت و موجودی", {"fields": ("price", "sale_price", "stock", "sku", "barcode", "weight_grams")}),
        ("دسته‌بندی", {"fields": ("brand", "categories")}),
        ("محتوا", {"fields": ("short_description", "description", "attributes")}),
        ("جستجو", {"fields": ("search_keywords",)}),
        ("سئو", {"fields": ("seo_title", "seo_description")}),
    )

    @admin.action(description="فعال کردن محصولات انتخاب‌شده")
    def activate(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=Product.Status.ACTIVE)} محصول فعال شد.")

    @admin.action(description="غیرفعال کردن محصولات انتخاب‌شده")
    def deactivate(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=Product.Status.INACTIVE)} محصول غیرفعال شد.")

    @admin.action(description="افزودن به محصولات منتخب")
    def feature(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_featured=True)} محصول منتخب شد.")

    @admin.action(description="حذف از محصولات منتخب")
    def unfeature(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_featured=False)} محصول از منتخب‌ها خارج شد.")

    @admin.action(description="تبلیغ در پرفروش‌ترین‌ها")
    def pin_bestseller(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_bestseller_pinned=True)} محصول به ابتدای پرفروش‌ها اضافه شد.")

    @admin.action(description="حذف از تبلیغ در پرفروش‌ترین‌ها")
    def unpin_bestseller(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_bestseller_pinned=False)} محصول از ابتدای پرفروش‌ها خارج شد.")
