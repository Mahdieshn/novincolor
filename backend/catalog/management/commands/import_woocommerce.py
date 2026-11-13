"""Import products, categories and brands from a WooCommerce CSV export.

The CSV has no slugs, so they are read from the shop's public Store API
(/wp-json/wc/store/v1/products), matched by WooCommerce id. Products that are
not public there (drafts) get a slug made from their name.

Safe to run repeatedly: rows are matched by legacy_id and updated in place.
    manage.py import_woocommerce export.csv --dry-run
    manage.py import_woocommerce export.csv
    manage.py import_woocommerce export.csv --images
"""

import csv
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, unquote, urlparse, urlunparse

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from catalog.models import Brand, Category, Product, ProductImage

COL = {
    "id": "شناسه",
    "sku": "شناسه محصول",
    "name": "نام",
    "published": "منتشر شده",
    "short": "توضیح کوتاه",
    "description": "توضیحات",
    "in_stock": "در انبار؟",
    "stock": "انبار",
    "weight": "وزن (گرم)",
    "sale": "قیمت فروش فوق‌العاده",
    "price": "قیمت اصلی",
    "categories": "دسته‌ها",
    "images": "تصاویر",
    "position": "موقعیت قرارگیری",
}
BRAND_ATTRIBUTE = "برند"
USER_AGENT = "Mozilla/5.0 (novincolor-import)"


def fetch(url, method="GET", timeout=60):
    parts = urlparse(url)
    url = urlunparse(parts._replace(path=quote(unquote(parts.path), safe="/")))
    request = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(request, timeout=timeout)


def to_int(value, default=None):
    value = (value or "").strip().replace(",", "")
    if not value:
        return default
    try:
        return int(float(value))
    except ValueError:
        return default


def clean_html(text):
    """WooCommerce's CSV writes line breaks as a literal backslash-n (often after a real CR)."""
    return text.replace("\r\n", "\n").replace("\\n", "\n").replace("\r", "").strip()


def make_slug(text):
    return slugify(text, allow_unicode=True) or "item"


def unique(slug, taken):
    candidate, n = slug, 2
    while candidate in taken:
        candidate = f"{slug}-{n}"
        n += 1
    taken.add(candidate)
    return candidate


class Command(BaseCommand):
    help = "Import products from a WooCommerce CSV export."

    def add_arguments(self, parser):
        parser.add_argument("csv_path")
        parser.add_argument("--site", default="https://novincolor.com")
        parser.add_argument("--dry-run", action="store_true", help="Change nothing; report and measure images.")
        parser.add_argument("--images", action="store_true", help="Download product images.")

    def handle(self, csv_path, site, dry_run, images, **options):
        csv.field_size_limit(10**9)
        try:
            with open(csv_path, encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        except OSError as exc:
            raise CommandError(exc) from exc
        missing = [c for c in COL.values() if c not in rows[0]]
        if missing:
            raise CommandError(f"Columns missing in CSV: {missing}")

        api = self.fetch_store_api(site)
        self.stdout.write(f"CSV rows: {len(rows)}, Store API products: {len(api)}")

        with transaction.atomic():
            stats = self.import_rows(rows, api)
            if dry_run:
                transaction.set_rollback(True)

        prefix = "DRY RUN - nothing saved. " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(f"{prefix}{stats}"))

        if dry_run:
            self.measure_images(rows)
        elif images:
            self.download_images(rows)

    # -- Store API ---------------------------------------------------------

    def fetch_store_api(self, site):
        items, page = {}, 1
        while True:
            url = f"{site}/wp-json/wc/store/v1/products?per_page=100&page={page}"
            with fetch(url) as response:
                batch = json.load(response)
                pages = int(response.headers.get("X-WP-TotalPages", 1))
            items.update({item["id"]: item for item in batch})
            if page >= pages:
                break
            page += 1
        prices = next(iter(items.values()), {}).get("prices", {})
        self.stdout.write(
            f"Store currency: {prices.get('currency_code')} (symbol {prices.get('currency_symbol')!r}, "
            f"minor unit {prices.get('currency_minor_unit')})"
        )
        return items

    # -- import ------------------------------------------------------------

    def import_rows(self, rows, api):
        category_slugs = {}
        for item in api.values():
            for cat in item.get("categories", []):
                category_slugs[cat["name"]] = (cat["id"], unquote(cat["slug"]))
        ids = [to_int(r[COL["id"]]) for r in rows]
        taken_cat = set(Category.objects.values_list("slug", flat=True))
        taken_brand = set(Brand.objects.values_list("slug", flat=True))
        taken_prod = set(Product.objects.exclude(legacy_id__in=ids).values_list("slug", flat=True))
        stats = {"created": 0, "updated": 0, "inactive": 0, "no_api_slug": 0, "stock_guess": 0}

        for row in rows:
            wc_id = to_int(row[COL["id"]])
            name = row[COL["name"]].strip()
            api_item = api.get(wc_id)
            existing = Product.objects.filter(legacy_id=wc_id).first()

            if existing:
                slug = existing.slug
                taken_prod.add(slug)
            elif api_item:
                slug = unique(unquote(api_item["slug"]), taken_prod)
            else:
                slug = unique(make_slug(name), taken_prod)
                stats["no_api_slug"] += 1

            price = to_int(row[COL["price"]], 0)
            sale = to_int(row[COL["sale"]])
            if sale is not None and sale >= price:
                self.stderr.write(f"[{wc_id}] sale price {sale} >= price {price}, ignoring sale")
                sale = None

            stock = to_int(row[COL["stock"]])
            if stock is None:
                stock = 1 if row[COL["in_stock"]].strip() == "1" else 0
                stats["stock_guess"] += 1
                self.stderr.write(f"[{wc_id}] empty stock, guessed {stock}: {name}")

            brand, attributes = None, []
            for n in (1, 2, 3):
                attr_name = (row.get(f"نام ویژگی {n}") or "").strip()
                attr_value = (row.get(f"مقدار ویژگی {n}") or "").strip()
                if not attr_name or not attr_value:
                    continue
                if attr_name == BRAND_ATTRIBUTE:
                    brand = self.get_brand(attr_value, taken_brand)
                else:
                    attributes.append({"name": attr_name, "value": attr_value})

            published = row[COL["published"]].strip() == "1"
            status = Product.Status.ACTIVE if published else Product.Status.INACTIVE
            if not published:
                stats["inactive"] += 1

            product, created = Product.objects.update_or_create(
                legacy_id=wc_id,
                defaults={
                    "name": name,
                    "slug": slug,
                    "sku": row[COL["sku"]].strip(),
                    "short_description": clean_html(row[COL["short"]]),
                    "description": clean_html(row[COL["description"]]),
                    "price": price,
                    "sale_price": sale,
                    "stock": stock,
                    "weight_grams": to_int(row[COL["weight"]]),
                    "brand": brand,
                    "attributes": attributes,
                    "status": status,
                    "sort_order": to_int(row[COL["position"]], 0),
                },
            )
            stats["created" if created else "updated"] += 1

            categories = []
            for cat_name in [c.strip() for c in row[COL["categories"]].split(",") if c.strip()]:
                cat_id, cat_slug = category_slugs.get(cat_name, (None, None))
                category = Category.objects.filter(name=cat_name).first()
                if not category:
                    category = Category.objects.create(
                        name=cat_name,
                        slug=unique(cat_slug or make_slug(cat_name), taken_cat),
                        legacy_id=cat_id,
                    )
                categories.append(category)
            product.categories.set(categories)

        stats["categories"] = Category.objects.count()
        stats["brands"] = Brand.objects.count()
        return stats

    def get_brand(self, name, taken):
        brand = Brand.objects.filter(name=name).first()
        if not brand:
            brand = Brand.objects.create(name=name, slug=unique(make_slug(name), taken))
        return brand

    # -- images ------------------------------------------------------------

    @staticmethod
    def image_urls(row):
        return [u.strip() for u in row[COL["images"]].split(",") if u.strip().startswith("http")]

    def measure_images(self, rows):
        urls = sorted({u for r in rows for u in self.image_urls(r)})

        def size(url):
            try:
                with fetch(url, method="HEAD", timeout=30) as response:
                    return int(response.headers.get("Content-Length", 0))
            except Exception:
                return None

        with ThreadPoolExecutor(8) as pool:
            sizes = list(pool.map(size, urls))
        known = [s for s in sizes if s is not None]
        failed = sum(1 for s in sizes if s is None)
        self.stdout.write(
            f"Images: {len(urls)} unique files, total {sum(known) / 1e6:.1f} MB "
            f"(largest {max(known, default=0) / 1e6:.2f} MB), size unknown/unreachable: {failed}"
        )

    def download_images(self, rows):
        done = skipped = failed = 0
        for row in rows:
            product = Product.objects.filter(legacy_id=to_int(row[COL["id"]])).first()
            if not product:
                skipped += 1
                continue
            have = set(product.images.values_list("sort_order", flat=True))
            for order, url in enumerate(self.image_urls(row)):
                if order in have:
                    skipped += 1
                    continue
                try:
                    with fetch(url) as response:
                        data = response.read()
                except Exception as exc:
                    failed += 1
                    self.stderr.write(f"image failed {url}: {exc}")
                    continue
                filename = unquote(urlparse(url).path.rsplit("/", 1)[-1])
                image = ProductImage(product=product, alt=product.name, sort_order=order)
                image.image.save(filename, ContentFile(data), save=True)
                done += 1
        self.stdout.write(
            self.style.SUCCESS(f"Images downloaded: {done}, images already present: {skipped}, failed: {failed}")
        )
