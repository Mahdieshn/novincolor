from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ValidationError
from django.db import models

from core.image_storage import image_storage

from .icons import normalize_icon_name


class Category(models.Model):
    name = models.CharField("نام", max_length=200)
    slug = models.CharField("نامک", max_length=255, unique=True)
    legacy_id = models.PositiveIntegerField(null=True, blank=True, unique=True, editable=False)
    sort_order = models.PositiveIntegerField("ترتیب", default=0)
    image = models.ImageField("تصویر", upload_to="categories/", storage=image_storage, null=True, blank=True)
    icon = models.CharField(
        "نام آیکون Lucide", max_length=80, blank=True, default="paintbrush",
        validators=[normalize_icon_name],
        help_text="نام انگلیسی مانند spray-can؛ هنگام ذخیره، آیکون دریافت می‌شود. برای حذف آیکون این فیلد را خالی کنید. تصویر دسته بر آیکون اصلی کارت اولویت دارد.",
    )
    seo_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    seo_description = models.CharField("توضیح سئو", max_length=500, blank=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "دسته"
        verbose_name_plural = "دسته‌ها"

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField("نام", max_length=200, unique=True)
    slug = models.CharField("نامک", max_length=255, unique=True)
    sort_order = models.PositiveIntegerField("ترتیب", default=0)
    image = models.ImageField("تصویر", upload_to="brands/", storage=image_storage, null=True, blank=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "برند"
        verbose_name_plural = "برندها"

    def __str__(self):
        return self.name


class Product(models.Model):
    class Status(models.IntegerChoices):
        INACTIVE = 0, "غیرفعال"
        ACTIVE = 1, "فعال"

    legacy_id = models.PositiveIntegerField(null=True, blank=True, unique=True, editable=False)
    name = models.CharField("نام", max_length=255)
    slug = models.CharField("نامک", max_length=255, unique=True)
    sku = models.CharField("کد کالا (SKU)", max_length=100, blank=True)
    barcode = models.CharField("بارکد (GTIN)", max_length=20, blank=True)
    short_description = models.TextField("توضیح کوتاه", blank=True)
    description = models.TextField("توضیحات", blank=True)
    price = models.PositiveIntegerField("قیمت (تومان)")
    sale_price = models.PositiveIntegerField("قیمت حراج (تومان)", null=True, blank=True)
    stock = models.PositiveIntegerField("موجودی", default=0)
    weight_grams = models.PositiveIntegerField("وزن (گرم)", null=True, blank=True)
    brand = models.ForeignKey(
        Brand, verbose_name="برند", null=True, blank=True, on_delete=models.SET_NULL, related_name="products"
    )
    categories = models.ManyToManyField(Category, verbose_name="دسته‌ها", blank=True, related_name="products")
    attributes = models.JSONField(
        "ویژگی‌ها",
        default=list,
        blank=True,
        help_text='لیست مرتب: [{"name": "رایحه", "value": "سیب"}]',
    )
    status = models.PositiveSmallIntegerField("وضعیت", choices=Status, default=Status.ACTIVE)
    sort_order = models.IntegerField("ترتیب نمایش", default=0)
    is_featured = models.BooleanField(
        "محصول منتخب", default=False, db_index=True,
        help_text="محصولات منتخب در اسلایدر «محصولات منتخب» صفحهٔ اول نمایش داده می‌شوند (به ترتیب نمایش).",
    )
    is_bestseller_pinned = models.BooleanField(
        "تبلیغ در پرفروش‌ترین‌ها", default=False, db_index=True,
        help_text="این محصول حتی بدون فروش، در ابتدای اسلایدر «پرفروش‌ترین‌ها» (به ترتیب نمایش) و پیش از محصولات پرفروش خودکار می‌آید.",
    )
    seo_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    seo_description = models.CharField("توضیح سئو", max_length=500, blank=True)
    search_keywords = models.TextField(
        "کلمات مرتبط", blank=True,
        help_text="کلماتی که مشتری ممکن است به‌جای نام محصول جستجو کند؛ هر کلمه یا عبارت در یک خط یا با ویرگول جدا. "
                  "مثلاً برای «پولیش»: واکس، براق‌کننده. مشتری با این کلمات هم این محصول را در جستجو می‌بیند.",
    )
    # Normalised copies used only by search (see catalog/search.py); kept up to date by signals.
    search_title = models.TextField(editable=False, blank=True, default="")
    search_text = models.TextField(editable=False, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    comments = GenericRelation("comments.Comment")

    class Meta:
        ordering = ["sort_order", "-id"]
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"
        indexes = [models.Index(fields=["status", "sort_order"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(sale_price__isnull=True) | models.Q(sale_price__lt=models.F("price")),
                name="product_sale_price_below_price",
            ),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        from .search import build_search_fields, invalidate_vocabulary

        self.search_title, self.search_text = build_search_fields(self)
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = {*update_fields, "search_title", "search_text"}
        super().save(*args, **kwargs)
        invalidate_vocabulary()

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def final_price(self):
        return self.sale_price if self.sale_price is not None else self.price

    def clean(self):
        if self.sale_price is not None and self.price is not None and self.sale_price >= self.price:
            raise ValidationError({"sale_price": "قیمت حراج باید کمتر از قیمت اصلی باشد."})
        attrs = self.attributes
        if not isinstance(attrs, list) or any(
            not isinstance(item, dict)
            or not str(item.get("name", "")).strip()
            or not str(item.get("value", "")).strip()
            or set(item) - {"name", "value"}
            for item in attrs
        ):
            raise ValidationError(
                {"attributes": 'ویژگی‌ها باید لیستی از {"name": ..., "value": ...} با مقدار غیرخالی باشد.'}
            )


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("تصویر", upload_to="products/", storage=image_storage)
    alt = models.CharField("متن جایگزین", max_length=255, blank=True)
    sort_order = models.PositiveIntegerField("ترتیب", default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "تصویر محصول"
        verbose_name_plural = "تصاویر محصول"

    def __str__(self):
        return f"{self.product_id}#{self.sort_order}"
