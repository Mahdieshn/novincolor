from django.contrib import admin

from .models import Brand, Category, Product, ProductImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "sort_order")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "price", "sale_price", "stock", "brand", "status")
    list_filter = ("status", "brand", "categories")
    search_fields = ("name", "slug", "sku", "barcode")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("categories",)
    list_select_related = ("brand",)
    list_editable = ("stock", "price", "sale_price")
    actions = ["activate", "deactivate"]
    inlines = [ProductImageInline]
    fieldsets = (
        (None, {"fields": ("name", "slug", "status", "sort_order")}),
        ("قیمت و موجودی", {"fields": ("price", "sale_price", "stock", "sku", "barcode", "weight_grams")}),
        ("دسته‌بندی", {"fields": ("brand", "categories")}),
        ("محتوا", {"fields": ("short_description", "description", "attributes")}),
        ("سئو", {"fields": ("seo_title", "seo_description")}),
    )

    @admin.action(description="فعال کردن محصولات انتخاب‌شده")
    def activate(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=Product.Status.ACTIVE)} محصول فعال شد.")

    @admin.action(description="غیرفعال کردن محصولات انتخاب‌شده")
    def deactivate(self, request, queryset):
        self.message_user(request, f"{queryset.update(status=Product.Status.INACTIVE)} محصول غیرفعال شد.")
