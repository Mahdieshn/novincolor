"""Create a small set of fake catalog data so a frontend developer can work
without the real WooCommerce export.

    manage.py seed_demo          # create / refresh the demo data
    manage.py seed_demo --clear  # remove it again

Demo rows are recognisable by the "demo-" slug prefix and never touch real data.
"""

import io

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw

from catalog.models import Brand, Category, Product, ProductImage

PREFIX = "demo-"

CATEGORIES = [
    ("پولیش و واکس", "polish-wax"),
    ("اسپری رنگ", "color-spray"),
    ("مواد نظافت و نگهداری خودرو", "maintenance"),
    ("لوازم فرایند رنگ و پولیش", "tools"),
]
BRANDS = [("منزرنا", "menzerna"), ("نوول", "novol"), ("ام‌ایکس‌اس", "mxs")]

# name, category index, brand index, price, sale_price, stock, attributes
PRODUCTS = [
    ("پولیش زبر یک کیلوگرم", 0, 0, 920000, None, 12, [{"name": "حجم", "value": "۱ کیلوگرم"}]),
    ("پولیش نرم یک کیلوگرم", 0, 0, 880000, 790000, 5, [{"name": "حجم", "value": "۱ کیلوگرم"}]),
    ("پولیش زبر نوول", 0, 1, 4990000, None, 3, []),
    ("واکس سطحی", 0, 1, 350000, None, 0, [{"name": "رایحه", "value": "سیب"}]),
    ("اسپری رنگ مشکی مات", 1, 2, 120000, None, 40, [{"name": "رنگ", "value": "مشکی"}]),
    ("اسپری رنگ طلایی", 1, 2, 135000, 110000, 8, [{"name": "رنگ", "value": "طلایی"}]),
    ("اسپری رنگ سفید", 1, 2, 120000, None, 0, [{"name": "رنگ", "value": "سفید"}]),
    ("شامپو خودرو", 2, None, 95000, None, 60, [{"name": "رایحه", "value": "گل"}, {"name": "حجم", "value": "۵۰۰ میلی‌لیتر"}]),
    ("مایع تمیزکننده داخل خودرو", 2, None, 110000, None, 25, []),
    ("دستمال میکروفایبر", 3, None, 45000, None, 100, [{"name": "ابعاد", "value": "۴۰×۴۰"}]),
    ("اسفنج پولیش", 3, 0, 60000, None, 30, []),
    ("چسب کاغذی", 3, None, 25000, None, 200, []),
]


def placeholder(text, color):
    image = Image.new("RGB", (600, 600), color)
    ImageDraw.Draw(image).text((20, 20), text, fill="white")
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = "Create fake catalog data for frontend development."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Delete the demo data.")

    @transaction.atomic
    def handle(self, clear, **options):
        Product.objects.filter(slug__startswith=PREFIX).delete()
        if clear:
            Category.objects.filter(slug__startswith=PREFIX).delete()
            Brand.objects.filter(slug__startswith=PREFIX).delete()
            self.stdout.write("Demo data removed.")
            return

        categories = [
            Category.objects.update_or_create(
                slug=PREFIX + slug, defaults={"name": name, "sort_order": i}
            )[0]
            for i, (name, slug) in enumerate(CATEGORIES)
        ]
        brands = [
            Brand.objects.update_or_create(slug=PREFIX + slug, defaults={"name": name})[0]
            for name, slug in BRANDS
        ]
        palette = ["#1f6feb", "#8250df", "#bf3989", "#1a7f37", "#9a6700", "#cf222e"]
        for i, (name, cat, brand, price, sale, stock, attributes) in enumerate(PRODUCTS, start=1):
            product = Product.objects.create(
                name=name,
                slug=f"{PREFIX}{i}",
                sku=f"demo-{i:03d}",
                short_description=f"<p>{name} (نمونه آزمایشی)</p>",
                description=f"<p>توضیحات کامل {name}. این داده فقط برای توسعه است.</p>",
                price=price,
                sale_price=sale,
                stock=stock,
                weight_grams=500,
                brand=brands[brand] if brand is not None else None,
                attributes=attributes,
                sort_order=i,
                seo_title=f"خرید {name}",
                seo_description=f"{name} با بهترین قیمت",
            )
            product.categories.add(categories[cat])
            for order in range(2):
                image = ProductImage(product=product, alt=name, sort_order=order)
                image.image.save(
                    f"demo-{i}-{order}.png", placeholder(f"demo {i}.{order}", palette[(i + order) % 6]), save=True
                )
        self.stdout.write(self.style.SUCCESS(f"Demo data ready: {len(PRODUCTS)} products."))
