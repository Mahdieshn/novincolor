from django.test import Client, TestCase

from catalog.models import Product

URL = "/api/cart/validate/"


def product(slug, **kwargs):
    data = {"name": slug, "slug": slug, "price": 100000, "stock": 10}
    data.update(kwargs)
    return Product.objects.create(**data)


class CartValidateTests(TestCase):
    def post(self, items):
        return self.client.post(URL, {"items": items}, content_type="application/json")

    def test_ok_cart(self):
        a = product("a", price=100000, sale_price=80000, stock=5)
        b = product("b", price=50000, stock=3)
        r = self.post([{"product": a.id, "quantity": 2}, {"product": b.id, "quantity": 1}])
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertFalse(body["has_problems"])
        self.assertEqual(body["subtotal"], 2 * 80000 + 50000)
        line = body["items"][0]
        self.assertEqual(line["unit_price"], 80000)
        self.assertEqual(line["line_total"], 160000)
        self.assertEqual(line["max_quantity"], 5)
        self.assertEqual(line["problems"], [])
        self.assertEqual([i["product"] for i in body["items"]], [a.id, b.id])

    def test_max_quantity_capped_at_99(self):
        p = product("big", stock=500)
        self.assertEqual(self.post([{"product": p.id, "quantity": 1}]).json()["items"][0]["max_quantity"], 99)

    def test_unavailable_missing_and_inactive(self):
        inactive = product("off", status=Product.Status.INACTIVE)
        r = self.post([{"product": inactive.id, "quantity": 1}, {"product": 999999, "quantity": 2}])
        body = r.json()
        self.assertTrue(body["has_problems"])
        self.assertEqual(body["subtotal"], 0)
        for line in body["items"]:
            self.assertEqual([p["code"] for p in line["problems"]], ["unavailable"])
            self.assertIsNone(line["name"])
            self.assertIsNone(line["unit_price"])
            self.assertIsNone(line["line_total"])
            self.assertEqual(line["max_quantity"], 0)

    def test_inactive_product_details_not_leaked(self):
        inactive = product("secret", name="مخفی", status=Product.Status.INACTIVE)
        line = self.post([{"product": inactive.id, "quantity": 1}]).json()["items"][0]
        self.assertNotIn("مخفی", str(line))

    def test_out_of_stock(self):
        p = product("empty", stock=0)
        body = self.post([{"product": p.id, "quantity": 1}]).json()
        line = body["items"][0]
        self.assertEqual([x["code"] for x in line["problems"]], ["out_of_stock"])
        self.assertEqual(line["unit_price"], 100000)
        self.assertEqual(line["max_quantity"], 0)
        self.assertEqual(body["subtotal"], 0)

    def test_insufficient_stock_counts_as_asked(self):
        p = product("few", stock=3)
        body = self.post([{"product": p.id, "quantity": 5}]).json()
        line = body["items"][0]
        self.assertEqual([x["code"] for x in line["problems"]], ["insufficient_stock"])
        self.assertEqual(line["problems"][0]["message"], "فقط ۳ عدد موجود است.")
        self.assertEqual(line["max_quantity"], 3)
        self.assertEqual(body["subtotal"], 500000)

    def test_price_changed(self):
        p = product("p", price=100000, sale_price=90000)
        ok = self.post([{"product": p.id, "quantity": 1, "price": 90000}]).json()
        self.assertFalse(ok["has_problems"])
        changed = self.post([{"product": p.id, "quantity": 1, "price": 100000}]).json()
        line = changed["items"][0]
        self.assertEqual([x["code"] for x in line["problems"]], ["price_changed"])
        self.assertEqual(line["unit_price"], 90000)
        self.assertEqual(changed["subtotal"], 90000)

    def test_client_cannot_set_price(self):
        p = product("p", price=100000)
        body = self.post([{"product": p.id, "quantity": 1, "price": 1}]).json()
        self.assertEqual(body["items"][0]["unit_price"], 100000)
        self.assertEqual(body["subtotal"], 100000)

    def test_malformed_requests(self):
        p = product("p")
        cases = [
            [],
            [{"product": p.id, "quantity": 0}],
            [{"product": p.id, "quantity": 100}],
            [{"product": p.id, "quantity": 1}, {"product": p.id, "quantity": 2}],
            [{"product": "x", "quantity": 1}],
            [{"quantity": 1}],
            [{"product": p.id, "quantity": 1, "price": -5}],
            [{"product": i + 1, "quantity": 1} for i in range(51)],
        ]
        for items in cases:
            with self.subTest(items=str(items)[:60]):
                self.assertEqual(self.post(items).status_code, 400)
        self.assertEqual(self.client.post(URL, {}, content_type="application/json").status_code, 400)

    def test_requires_csrf_header_like_other_posts(self):
        strict = Client(enforce_csrf_checks=True)
        r = strict.post(URL, {"items": []}, content_type="application/json")
        self.assertEqual(r.status_code, 403)

    def test_response_has_image(self):
        from catalog.models import ProductImage

        p = product("img")
        ProductImage.objects.create(product=p, image="products/x.jpg", alt="alt")
        line = self.post([{"product": p.id, "quantity": 1}]).json()["items"][0]
        self.assertEqual(line["image"]["alt"], "alt")
        self.assertTrue(line["image"]["url"].endswith("products/x.jpg"))

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(URL).status_code, 405)
