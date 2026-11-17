from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Brand, Category, Product



def make_product(**kwargs):
    data = {"name": "پولیش", "slug": "polish", "price": 920000}
    data.update(kwargs)
    return Product.objects.create(**data)


class ProductModelTests(TestCase):
    def test_defaults_and_status_values(self):
        product = make_product()
        self.assertEqual(product.status, 1)
        self.assertTrue(product.is_active)
        self.assertEqual(Product.Status.INACTIVE.value, 0)
        self.assertFalse(product.is_in_stock)
        self.assertEqual(product.attributes, [])

    def test_final_price_uses_sale_price(self):
        self.assertEqual(make_product().final_price, 920000)
        self.assertEqual(make_product(slug="b", sale_price=470000).final_price, 470000)

    def test_slug_unique_and_persian_slug_ok(self):
        make_product(slug="پولیش-زبر")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_product(slug="پولیش-زبر")

    def test_database_rejects_sale_price_not_below_price(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_product(sale_price=920000)

    def test_clean_rejects_bad_sale_price(self):
        with self.assertRaises(ValidationError):
            Product(name="x", slug="x", price=100, sale_price=100).full_clean()

    def test_clean_accepts_valid_attributes(self):
        product = Product(name="x", slug="x", price=100, attributes=[{"name": "رایحه", "value": "سیب"}])
        product.full_clean()

    def test_clean_rejects_bad_attributes(self):
        for bad in ({"a": 1}, [{"name": "رایحه"}], [{"name": "", "value": "x"}], [{"name": "a", "value": "b", "x": 1}], ["x"]):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                Product(name="x", slug="x", price=100, attributes=bad).full_clean()

    def test_categories_and_brand(self):
        brand = Brand.objects.create(name="منزرنا", slug="menzerna")
        product = make_product(brand=brand, stock=3)
        product.categories.add(
            Category.objects.create(name="پولیش واکس", slug="polish-wax"),
            Category.objects.create(name="اسپری", slug="spray"),
        )
        self.assertEqual(product.categories.count(), 2)
        self.assertTrue(product.is_in_stock)
        brand.delete()
        product.refresh_from_db()
        self.assertIsNone(product.brand)


class CatalogAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wax = Category.objects.create(name="پولیش واکس", slug="polish-wax", sort_order=1)
        cls.spray = Category.objects.create(name="اسپری رنگ", slug="spray", sort_order=2)
        cls.menzerna = Brand.objects.create(name="منزرنا", slug="menzerna")
        cls.a = make_product(name="پولیش زبر", slug="پولیش-زبر", price=920000, stock=5, brand=cls.menzerna,
                             sku="nc-1", sort_order=1, attributes=[{"name": "رایحه", "value": "سیب"}])
        cls.b = make_product(name="اسپری مشکی", slug="spray-black", price=100000, sale_price=80000, stock=0, sort_order=2)
        cls.c = make_product(name="مخفی", slug="hidden", price=1, status=Product.Status.INACTIVE)
        cls.a.categories.add(cls.wax)
        cls.b.categories.add(cls.spray, cls.wax)

    def get(self, url, **params):
        return self.client.get(url, params)

    def slugs(self, response):
        return [p["slug"] for p in response.json()["results"]]

    def test_list_shape_pagination_and_hides_inactive(self):
        r = self.get("/api/products/")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(set(body), {"count", "next", "previous", "results"})
        self.assertEqual(body["count"], 2)
        self.assertEqual(self.slugs(r), ["پولیش-زبر", "spray-black"])
        item = body["results"][1]
        self.assertEqual(item["final_price"], 80000)
        self.assertFalse(item["in_stock"])
        self.assertNotIn("stock", item)

    def test_page_size_capped(self):
        self.assertEqual(self.get("/api/products/", page_size=1).json()["results"].__len__(), 1)

    def test_filter_category_and_no_duplicates(self):
        self.assertEqual(self.slugs(self.get("/api/products/", category="polish-wax")), ["پولیش-زبر", "spray-black"])
        self.assertEqual(self.slugs(self.get("/api/products/", category="spray")), ["spray-black"])

    def test_filter_several_categories_and_brands(self):
        # OR within one filter, and a product in both categories is returned once.
        self.assertEqual(self.slugs(self.get("/api/products/", category=["polish-wax", "spray"])), ["پولیش-زبر", "spray-black"])
        self.assertEqual(self.get("/api/products/", category=["polish-wax", "spray"]).json()["count"], 2)
        self.assertEqual(self.slugs(self.get("/api/products/", brand=["menzerna", "unknown"])), ["پولیش-زبر"])
        # AND between different filters.
        self.assertEqual(self.slugs(self.get("/api/products/", category=["spray", "polish-wax"], brand=["menzerna"])), ["پولیش-زبر"])
        # Empty values are ignored; a single value keeps working.
        self.assertEqual(self.get("/api/products/", category=["", "spray"]).json()["count"], 1)
        self.assertEqual(self.get("/api/products/?category=").json()["count"], 2)

    def test_filter_brand_stock_search_price(self):
        self.assertEqual(self.slugs(self.get("/api/products/", brand="menzerna")), ["پولیش-زبر"])
        self.assertEqual(self.slugs(self.get("/api/products/", in_stock="1")), ["پولیش-زبر"])
        self.assertEqual(self.slugs(self.get("/api/products/", q="مشکی")), ["spray-black"])
        self.assertEqual(self.slugs(self.get("/api/products/", q="NC-1")), ["پولیش-زبر"])
        self.assertEqual(self.slugs(self.get("/api/products/", max_price=90000)), ["spray-black"])
        self.assertEqual(self.slugs(self.get("/api/products/", min_price=90000)), ["پولیش-زبر"])

    def test_ordering(self):
        self.assertEqual(self.slugs(self.get("/api/products/", ordering="price")), ["spray-black", "پولیش-زبر"])
        self.assertEqual(self.slugs(self.get("/api/products/", ordering="-price")), ["پولیش-زبر", "spray-black"])

    def test_featured_filter(self):
        self.assertEqual(self.get("/api/products/", featured=1).json()["count"], 0)
        Product.objects.filter(slug="spray-black").update(is_featured=True)
        self.assertEqual(self.slugs(self.get("/api/products/", featured=1)), ["spray-black"])
        self.assertEqual(self.get("/api/products/").json()["count"], 2)

    def test_bestselling_ranks_by_units_sold_in_paid_orders_only(self):
        from accounts.models import User
        from orders.models import Order, OrderItem

        user = User.objects.create(phone="09120000000")
        spray, polish = Product.objects.get(slug="spray-black"), Product.objects.get(slug="پولیش-زبر")

        def order(status, product, quantity):
            o = Order.objects.create(
                user=user, phone=user.phone, first_name="a", last_name="b", province="p", city="c",
                address="a", postal_code="1234567890", subtotal=1, total=1, status=status,
            )
            OrderItem.objects.create(order=o, product=product, name=product.name, unit_price=1, quantity=quantity)

        self.assertEqual(self.get("/api/products/", ordering="bestselling").json()["count"], 0)
        order("paid", spray, 1)
        order("shipped", polish, 3)
        order("cancelled", spray, 50)
        order("pending_payment", spray, 50)
        self.assertEqual(self.slugs(self.get("/api/products/", ordering="bestselling")), ["پولیش-زبر", "spray-black"])

    def test_bestselling_puts_admin_pinned_products_first(self):
        from accounts.models import User
        from orders.models import Order, OrderItem

        user = User.objects.create(phone="09120000001")
        spray, polish = Product.objects.get(slug="spray-black"), Product.objects.get(slug="پولیش-زبر")
        extra = make_product(slug="pinned-b", name="ب", price=1000, sort_order=5, is_bestseller_pinned=True)
        first = make_product(slug="pinned-a", name="الف", price=1000, sort_order=1, is_bestseller_pinned=True)
        order = Order.objects.create(
            user=user, phone=user.phone, first_name="a", last_name="b", province="p", city="c",
            address="a", postal_code="1234567890", subtotal=1, total=1, status="paid",
        )
        OrderItem.objects.create(order=order, product=polish, name="x", unit_price=1, quantity=9)
        OrderItem.objects.create(order=order, product=spray, name="y", unit_price=1, quantity=2)
        # Pinned ones lead in display order (even with no sales), then real best sellers by units sold.
        self.assertEqual(
            self.slugs(self.get("/api/products/", ordering="bestselling")),
            ["pinned-a", "pinned-b", "پولیش-زبر", "spray-black"],
        )
        # A pinned product that also sells is still listed only once.
        OrderItem.objects.create(order=order, product=first, name="z", unit_price=1, quantity=50)
        self.assertEqual(self.get("/api/products/", ordering="bestselling").json()["count"], 4)
        self.assertEqual(extra.is_bestseller_pinned, True)

    def test_bad_params_return_400(self):
        self.assertEqual(self.get("/api/products/", ordering="x").status_code, 400)
        self.assertEqual(self.get("/api/products/", min_price="abc").status_code, 400)
        self.assertEqual(self.get("/api/products/", max_price="-1").status_code, 400)

    def test_detail_persian_slug(self):
        r = self.client.get("/api/products/%D9%BE%D9%88%D9%84%DB%8C%D8%B4-%D8%B2%D8%A8%D8%B1/")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["sku"], "nc-1")
        self.assertEqual(body["attributes"], [{"name": "رایحه", "value": "سیب"}])
        self.assertEqual(body["brand"]["slug"], "menzerna")
        self.assertEqual(body["categories"][0]["slug"], "polish-wax")
        self.assertEqual(body["seo_title"], "پولیش زبر")

    def test_detail_hides_inactive_and_missing(self):
        self.assertEqual(self.client.get("/api/products/hidden/").status_code, 404)
        self.assertEqual(self.client.get("/api/products/nope/").status_code, 404)

    def test_categories_count_only_active(self):
        make_product(slug="c2", name="c2", status=Product.Status.INACTIVE).categories.add(self.wax)
        r = self.client.get("/api/categories/")
        counts = {c["slug"]: c["product_count"] for c in r.json()}
        self.assertEqual(counts, {"polish-wax": 2, "spray": 1})

    def test_brands(self):
        self.assertEqual(self.client.get("/api/brands/").json()[0]["slug"], "menzerna")

    def test_write_methods_not_allowed(self):
        self.assertEqual(self.client.post("/api/products/", {}).status_code, 405)


class ApiContractTests(TestCase):
    def test_404_message_is_persian(self):
        r = self.client.get("/api/products/nope/")
        self.assertEqual(r.json(), {"detail": "یافت نشد."})

    def test_pagination_links_are_relative(self):
        for i in range(3):
            make_product(slug=f"p{i}", name=f"p{i}")
        body = self.client.get("/api/products/", {"page_size": 1}).json()
        self.assertEqual(body["next"], "/api/products/?page=2&page_size=1")
        self.assertIsNone(body["previous"])

    def test_clean_html_fixes_woocommerce_line_breaks(self):
        from catalog.management.commands.import_woocommerce import clean_html

        self.assertEqual(clean_html("<ul>\r\n <li>a</li>\n</ul> "), "<ul>\n <li>a</li>\n</ul>")
