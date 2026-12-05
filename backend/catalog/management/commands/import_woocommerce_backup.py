"""Import the catalog, customer accounts and order history from a Duplicator backup."""

import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import unquote
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone as django_timezone
from PIL import Image

from accounts.models import Address, User
from accounts.phone import DIGIT_TABLE, normalize_phone
from catalog.models import Brand, Category, Product, ProductImage
from catalog.woocommerce_dump import load_dump
from core.image_storage import image_storage
from core.models import City
from orders.models import Order, OrderItem, Payment
from post.sanitize import clean_html

from .import_woocommerce import make_slug, unique


STATUS = {
    "wc-completed": Order.Status.SHIPPED,
    "wc-processing": Order.Status.PROCESSING,
    "wc-cancelled": Order.Status.CANCELLED,
    "wc-failed": Order.Status.CANCELLED,
    "wc-pending": Order.Status.CANCELLED,
    "wc-on-hold": Order.Status.CANCELLED,
    "wc-refunded": Order.Status.CANCELLED,
}
GATEWAYS = {"pas": "saderat", "irankish5": "kish"}
CONTACT_FIELDS = (
    "first_name", "last_name", "phone", "email", "address_1", "address_2",
    "city", "state", "postcode", "country", "district", "company",
)
TEHRAN = ZoneInfo("Asia/Tehran")


def index_metadata(rows, id_field):
    result = defaultdict(dict)
    for row in rows:
        result[row[id_field]][row["meta_key"]] = row["meta_value"]
    return result


def first_phone(*values):
    for value in values:
        try:
            return normalize_phone(value)
        except ValidationError:
            continue
    return ""


def contact(meta, prefix):
    return {field: meta.get(prefix + field) or "" for field in CONTACT_FIELDS}


def value_or_blank(contact_data, key, limit):
    return contact_data.get(key, "").strip()[:limit]


def address_text(contact_data):
    return "، ".join(contact_data[key].strip() for key in ("district", "address_1", "address_2") if contact_data[key].strip())


def location_key(name):
    return re.sub(r"\s+", "", name.translate(str.maketrans("يك‌", "یک "))).casefold()


def amount(value):
    number = Decimal(value or "0")
    if not number.is_finite() or number < 0:
        raise ValueError("invalid non-negative amount")
    return int(round(number))


def timestamp(value, zone=timezone.utc):
    if not value or value.startswith("0000-"):
        return None
    if value.isascii() and value.isdecimal():
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    return datetime.fromisoformat(value).replace(tzinfo=zone)


def dated_post(post, field):
    return timestamp(post[field + "_gmt"]) or timestamp(post[field], TEHRAN)


class Command(BaseCommand):
    help = "Import an IRT WooCommerce Duplicator backup and local wp-content/uploads."

    def add_arguments(self, parser):
        parser.add_argument("dump", type=Path)
        parser.add_argument("--uploads", type=Path)
        parser.add_argument("--skip-images", action="store_true", help="Import records without importing media files.")
        parser.add_argument("--prefix", default="won_")
        parser.add_argument("--dry-run", action="store_true", help="Roll back the database and skip writing media files.")

    def handle(self, dump, uploads, prefix, dry_run, skip_images, **options):
        if not skip_images and (uploads is None or not uploads.is_dir()):
            raise CommandError("Provide the uploads directory with --uploads, or use --skip-images.")
        if not re.fullmatch(r"[a-zA-Z0-9_]+", prefix):
            raise CommandError("Invalid WordPress table prefix.")
        try:
            self.rows = load_dump(dump, prefix)
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.uploads = None if skip_images else uploads.resolve()
        self.dry_run = dry_run
        self.stats = Counter()
        self.missing_images = set()
        self.images = {}
        self.posts = {row["ID"]: row for row in self.rows["posts"]}
        self.meta = index_metadata(self.rows["postmeta"], "post_id")
        self.termmeta = index_metadata(self.rows["termmeta"], "term_id")
        self.user_meta = index_metadata(self.rows["usermeta"], "user_id")
        self.item_meta = index_metadata(self.rows["woocommerce_order_itemmeta"], "order_item_id")
        self.order_items = defaultdict(list)
        for item in self.rows["woocommerce_order_items"]:
            self.order_items[item["order_id"]].append(item)
        source_options = {row["option_name"]: row["option_value"] for row in self.rows["options"]}
        if source_options.get("woocommerce_currency") != "IRT" or source_options.get("woocommerce_weight_unit") != "g":
            raise CommandError("Expected the source shop to use toman and grams.")
        if any(post["post_type"] in {"product_variation", "shop_order_refund"} for post in self.posts.values()):
            raise CommandError("This importer requires simple products and orders without separate refund records.")
        self.cities = {
            (location_key(city.province.name), location_key(city.name)): city
            for city in City.objects.select_related("province")
        }
        self.orders = [post for post in self.posts.values() if post["post_type"] == "shop_order"]
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_xact_lock(%s)", [801812742])
            self.import_catalog()
            self.import_customers(prefix)
            for post in self.orders:
                try:
                    self.import_order(post)
                except (ValueError, ArithmeticError) as exc:
                    raise CommandError(f"Invalid order data for WooCommerce ID {post['ID']}.") from exc
            if self.missing_images and not dry_run:
                raise CommandError(f"Unavailable attachments: {', '.join(sorted(self.missing_images))}. Database rolled back.")
            if dry_run:
                transaction.set_rollback(True)
        if self.missing_images:
            self.stderr.write(f"Unavailable attachment IDs: {', '.join(sorted(self.missing_images))}")
        if dry_run:
            self.stdout.write("Dry run: database rolled back and media files untouched.")
        self.stdout.write(str(dict(sorted(self.stats.items()))))

    def image_for(self, attachment_id, folder):
        if self.uploads is None or not attachment_id or attachment_id == "0":
            return ""
        cache_key = (folder, attachment_id)
        if cache_key in self.images:
            return self.images[cache_key]
        attached = self.meta[attachment_id].get("_wp_attached_file") or ""
        path = (self.uploads / unquote(attached)).resolve()
        try:
            if not path.is_relative_to(self.uploads):
                raise ValueError("attachment is outside the uploads directory")
            with Image.open(path) as image:
                image.verify()
        except (OSError, ValueError, KeyError, Image.DecompressionBombError):
            self.missing_images.add(attachment_id)
            self.images[cache_key] = ""
            return ""
        name = f"{folder}woocommerce-{int(attachment_id)}.webp"
        if not self.dry_run and not image_storage.exists(name):
            with path.open("rb") as source:
                name = image_storage.save(name, File(source))
        self.images[cache_key] = name
        return name

    def import_catalog(self):
        terms = {row["term_id"]: row for row in self.rows["terms"]}
        taxonomy = {row["term_taxonomy_id"]: row for row in self.rows["term_taxonomy"]}
        relationships = defaultdict(list)
        for row in self.rows["term_relationships"]:
            relationships[row["object_id"]].append(taxonomy[row["term_taxonomy_id"]])
        category_slugs = set(Category.objects.values_list("slug", flat=True))
        brand_slugs = set(Brand.objects.values_list("slug", flat=True))
        product_slugs = set(Product.objects.values_list("slug", flat=True))
        self.products = {}
        self.product_images = {}
        for post in self.posts.values():
            if post["post_type"] != "product":
                continue
            wc_id = post["ID"]
            meta = self.meta[wc_id]
            categories, attributes, brand = [], [], None
            for relation in relationships[wc_id]:
                kind = relation["taxonomy"]
                term_id = relation["term_id"]
                term = terms[term_id]
                name = term["name"][:200]
                slug = unquote(term["slug"])[:235] or make_slug(name)
                if kind == "product_cat":
                    category = Category.objects.filter(legacy_id=term_id).first()
                    if category is None:
                        category = Category.objects.filter(legacy_id__isnull=True, name=name).first()
                        if category is None:
                            category = Category(name=name, slug=unique(slug, category_slugs), icon="")
                        category.legacy_id = term_id
                        category.save()
                    if not category.image:
                        image = self.image_for(self.termmeta[term_id].get("thumbnail_id"), "categories/")
                        if image:
                            category.image = image
                            category.save(update_fields=["image"])
                    categories.append(category)
                elif kind in {"pa_brand", "yith_product_brand", "product_brand"}:
                    candidate = Brand.objects.filter(name=name).first()
                    if candidate is None:
                        candidate = Brand.objects.create(name=name, slug=unique(slug, brand_slugs))
                    if not candidate.image:
                        image = self.image_for(self.termmeta[term_id].get("thumbnail_id"), "brands/")
                        if image:
                            candidate.image = image
                            candidate.save(update_fields=["image"])
                    if brand is None or kind == "pa_brand":
                        brand = candidate
                elif kind.startswith("pa_"):
                    attributes.append({"name": kind[3:].replace("-", " "), "value": name})

            product = Product.objects.filter(legacy_id=wc_id).first()
            if product is None:
                price = amount(meta.get("_regular_price") or meta.get("_price"))
                sale = amount(meta["_sale_price"]) if meta.get("_sale_price") else None
                stock = meta.get("_stock")
                if not stock:
                    stock = "1" if meta.get("_stock_status") == "instock" else "0"
                    if stock == "1":
                        self.stats["products_with_untracked_available_stock"] += 1
                name = post["post_title"][:255]
                slug = unquote(post["post_name"]) or make_slug(name)
                product = Product.objects.create(
                    legacy_id=wc_id, slug=unique(slug[:235], product_slugs), name=name,
                    sku=(meta.get("_sku") or "")[:100],
                    short_description=clean_html(post["post_excerpt"]),
                    description=clean_html(post["post_content"]),
                    price=price, sale_price=sale if sale is not None and sale < price else None,
                    stock=max(0, int(Decimal(stock))),
                    weight_grams=amount(meta["_weight"]) if meta.get("_weight") else None,
                    status=Product.Status.ACTIVE if post["post_status"] == "publish" else Product.Status.INACTIVE,
                    sort_order=int(post["menu_order"]), brand=brand, attributes=attributes,
                )
                product.categories.set(categories)
                self.stats["products_created"] += 1
            self.products[wc_id] = product
            existing_images = {str(row.image): row for row in product.images.all()}
            imported_attachments = {Path(name).stem.removeprefix("woocommerce-") for name in existing_images
                                    if name.startswith(("woocommerce/", "products/woocommerce-"))}
            attachment_ids = dict.fromkeys([meta.get("_thumbnail_id"), *(meta.get("_product_image_gallery") or "").split(",")])
            for position, attachment_id in enumerate(filter(None, attachment_ids)):
                if attachment_id in imported_attachments:
                    continue
                image = self.image_for(attachment_id, "products/")
                if image and image not in existing_images:
                    alt = self.meta[attachment_id].get("_wp_attachment_image_alt") or product.name
                    ProductImage.objects.create(product=product, image=image, alt=alt[:255], sort_order=position)
                    self.stats["product_images_created"] += 1
            first_image = product.images.first()
            self.product_images[wc_id] = str(first_image.image) if first_image else ""
        self.stats["source_products"] = len(self.products)

    def archive_user(self, kind, key, details, date_joined):
        phone = f"{kind}{int(key):010d}"
        user, created = User.objects.get_or_create(
            phone=phone,
            defaults={**details, "password": "!", "is_active": False, "date_joined": date_joined},
        )
        self.stats[f"archived_{'customers' if kind == 'c' else 'guests'}_created"] += int(created)
        return user

    def save_address(self, user, billing):
        city = self.cities.get((location_key(billing["state"]), location_key(billing["city"])))
        address = address_text(billing)
        if city and address and user.addresses.count() < Address.MAX_PER_USER:
            Address.objects.get_or_create(
                user=user, province=city.province, city=city, address=address,
                postal_code=value_or_blank(billing, "postcode", 10).translate(DIGIT_TABLE),
            )

    def import_customers(self, prefix):
        orders_by_customer = defaultdict(list)
        for order in self.orders:
            meta = self.meta[order["ID"]]
            if customer_id := meta.get("_customer_user"):
                orders_by_customer[customer_id].append(meta)
        self.customers = {}
        for row in self.rows["users"]:
            wc_id = row["ID"]
            meta = self.user_meta[wc_id]
            roles = set(re.findall(r'"([^"]+)";b:1', meta.get(prefix + "capabilities") or ""))
            if not (roles & {"customer", "subscriber"} or wc_id in orders_by_customer):
                continue
            self.stats["source_registered_customers"] += 1
            user = User.objects.filter(legacy_id=wc_id).first()
            billing = contact(meta, "billing_")
            billing["shipping"] = contact(meta, "shipping_")
            phone = first_phone(billing["phone"], meta.get("digits_phone"), meta.get("digits_phone_no"), row["user_login"])
            if not phone:
                order_phones = {first_phone(order.get("_billing_phone")) for order in orders_by_customer[wc_id]} - {""}
                if len(order_phones) == 1:
                    phone = order_phones.pop()
            joined = timestamp(row["user_registered"]) or django_timezone.now()
            details = {
                "first_name": (billing["first_name"] or meta.get("first_name") or "")[:150],
                "last_name": (billing["last_name"] or meta.get("last_name") or "")[:150],
                "email": (billing["email"] or row["user_email"] or "")[:254],
            }
            if user is None:
                if phone:
                    user, created = User.objects.get_or_create(
                        phone=phone,
                        defaults={**details, "password": "!", "date_joined": joined},
                    )
                    self.stats["registered_accounts_created"] += int(created)
                    if user.is_staff or user.legacy_id:
                        self.stats["registered_phone_conflicts"] += 1
                        user = None
                if user is None:
                    billing["source_phone"] = phone
                    user = self.archive_user("c", wc_id, details, joined)
                user.legacy_id = wc_id
                user.legacy_billing = billing
                user.save(update_fields=["legacy_id", "legacy_billing"])
                self.save_address(user, billing)
                self.save_address(user, billing["shipping"])
            self.customers[wc_id] = user

    def import_order(self, post):
        wc_id = post["ID"]
        if Order.objects.filter(legacy_id=wc_id).exists():
            self.stats["orders_already_present"] += 1
            return
        meta = self.meta[wc_id]
        if meta.get("_order_currency") != "IRT" or post["post_status"] not in STATUS:
            raise ValueError("unsupported currency or status")
        created_at = dated_post(post, "post_date")
        if created_at is None:
            raise ValueError("missing creation date")
        modified_at = dated_post(post, "post_modified") or created_at
        billing = contact(meta, "_billing_")
        shipping = contact(meta, "_shipping_")
        for field in CONTACT_FIELDS:
            shipping[field] = shipping[field] or billing[field]
        phone = first_phone(billing["phone"])
        details = {
            "first_name": value_or_blank(billing, "first_name", 150),
            "last_name": value_or_blank(billing, "last_name", 150),
            "email": value_or_blank(billing, "email", 254),
        }
        user = self.customers.get(meta.get("_customer_user"))
        if user is None and phone:
            user, created = User.objects.get_or_create(
                phone=phone, defaults={**details, "password": "!", "date_joined": created_at},
            )
            self.stats["guest_accounts_created"] += int(created)
            if user.is_staff:
                user = None
        if user is None:
            user = self.archive_user("g", wc_id, {**details, "legacy_billing": billing}, created_at)
        if not phone:
            self.stats["orders_without_valid_billing_phone"] += 1

        total = amount(meta["_order_total"])
        raw_shipping_cost = amount(meta.get("_order_shipping")) + amount(meta.get("_order_shipping_tax"))
        shipping_cost = min(raw_shipping_cost, total)
        paid_at = timestamp(meta.get("_date_paid"))
        completed_at = timestamp(meta.get("_date_completed"))
        tracking = meta.get("_shipping_puiw_invoice_track_id") or meta.get("puiw_invoice_track_id") or ""
        recipient_phone = first_phone(shipping["phone"])
        has_recipient = recipient_phone and any(shipping[field] != billing[field] for field in ("phone", "first_name", "last_name"))
        gateway = GATEWAYS.get(meta.get("_payment_method"), (meta.get("_payment_method") or "")[:20])
        reference = (meta.get("_transaction_id") or "")[:100]
        legacy_items = [
            {"id": item["order_item_id"], "type": item["order_item_type"], "name": item["order_item_name"],
             "amounts": {key: value for key, value in self.item_meta[item["order_item_id"]].items()
                         if key in {"_qty", "_product_id", "_variation_id", "_line_subtotal", "_line_total",
                                    "_line_tax", "_line_subtotal_tax", "cost", "total_tax", "discount_amount",
                                    "discount_amount_tax", "method_id"}}}
            for item in self.order_items[wc_id]
        ]
        city = self.cities.get((location_key(shipping["state"]), location_key(shipping["city"])))
        order = Order.objects.create(
            legacy_id=wc_id, user=user, status=STATUS[post["post_status"]],
            first_name=details["first_name"], last_name=details["last_name"], phone=phone,
            recipient_first_name=value_or_blank(shipping, "first_name", 150) if has_recipient else "",
            recipient_last_name=value_or_blank(shipping, "last_name", 150) if has_recipient else "",
            recipient_phone=recipient_phone if has_recipient else "",
            province=value_or_blank(shipping, "state", 100), city=value_or_blank(shipping, "city", 100),
            province_ref=city.province if city else None, city_ref=city,
            address=address_text(shipping), postal_code=value_or_blank(shipping, "postcode", 10).translate(DIGIT_TABLE),
            note=post["post_excerpt"], subtotal=total - shipping_cost, shipping_cost=shipping_cost, total=total,
            payment_gateway=gateway, payment_reference=reference, paid_at=paid_at,
            shipped_at=completed_at if post["post_status"] == "wc-completed" else None,
            tracking_code=tracking[:50],
            legacy_details={
                "status": post["post_status"], "customer_id": meta.get("_customer_user"),
                "billing": billing, "shipping": shipping, "currency": "IRT", "items": legacy_items,
                "amounts": {key: meta.get(key) for key in ("_order_total", "_order_shipping", "_order_shipping_tax",
                            "_order_tax", "_cart_discount", "_cart_discount_tax")},
                "gateway": meta.get("_payment_method"), "transaction_id": meta.get("_transaction_id"),
                "tracking": tracking, "shipping_date": meta.get("_shipping_puiw_invoice_shipdate"),
            },
        )
        Order.objects.filter(pk=order.pk).update(created_at=created_at, updated_at=modified_at)
        items = []
        for item in legacy_items:
            if item["type"] != "line_item":
                continue
            values = item["amounts"]
            quantity = int(Decimal(values.get("_qty") or "0"))
            legacy_product_id = values.get("_product_id")
            product = self.products.get(legacy_product_id)
            line_total = Decimal(values.get("_line_total") or "0")
            items.append(OrderItem(
                order=order, product=product, name=item["name"][:255], slug=product.slug if product else "",
                image=self.product_images.get(legacy_product_id, ""), quantity=quantity,
                unit_price=amount(line_total / quantity) if quantity else 0,
            ))
        OrderItem.objects.bulk_create(items)
        if paid_at and gateway:
            payment = Payment.objects.create(
                order=order, gateway=gateway, amount=total, status=Payment.Status.SUCCEEDED,
                reference=reference, verified_at=paid_at,
            )
            Payment.objects.filter(pk=payment.pk).update(created_at=paid_at)
        self.stats["orders_created"] += 1
        self.stats["order_lines_created"] += len(items)
