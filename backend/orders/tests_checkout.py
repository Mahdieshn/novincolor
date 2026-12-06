from datetime import timedelta

from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone

from accounts.models import User
from catalog.models import Product
from core.models import City

from .checkout import advance_order, cancel_order
from .models import Order

CHECKOUT = "/api/checkout/"
ACTIVE_ORDER = "/api/orders/active/"


def product(slug, **kwargs):
    data = {"name": slug, "slug": slug, "price": 100000, "stock": 10}
    data.update(kwargs)
    return Product.objects.create(**data)


def location(province="تهران", city="تهران"):
    """Province and city ids as checkout expects them (the standard list is loaded by a migration)."""
    c = City.objects.get(province__name=province, name=city)
    return {"province": c.province_id, "city": c.id}


def payload(items, **over):
    data = {
        "items": items,
        "customer": {"first_name": "علی", "last_name": "رضایی", "phone": "09123456789"},
        "shipping": {**location(), "address": "خیابان آزادی", "postal_code": "1234567890"},
        "note": "",
    }
    data.update(over)
    return data


def make_order(user, **over):
    data = dict(
        user=user, phone=user.phone, first_name="a", last_name="b", province="p", city="c",
        address="a", postal_code="1234567890", subtotal=1, total=1,
    )
    data.update(over)
    return Order.objects.create(**data)


class CheckoutTests(TestCase):
    def setUp(self):
        cache.clear()
        self.a = product("a", price=100000, sale_price=80000, stock=5)
        self.b = product("b", price=50000, stock=3)

    def post(self, data, client=None):
        return (client or self.client).post(CHECKOUT, data, content_type="application/json")

    def test_order_for_someone_else(self):
        data = payload([{"product": self.a.id, "quantity": 1}], recipient={"first_name": "سارا", "last_name": "احمدی", "phone": "۰۹۱۳۱۱۱۱۱۱۱"})
        r = self.post(data)
        self.assertEqual(r.status_code, 201, r.content)
        order = Order.objects.get()
        self.assertEqual((order.recipient_first_name, order.recipient_last_name, order.recipient_phone), ("سارا", "احمدی", "09131111111"))
        self.assertTrue(order.has_other_recipient)

    def test_recipient_needs_a_valid_phone(self):
        data = payload([{"product": self.a.id, "quantity": 1}], recipient={"first_name": "سارا", "last_name": "احمدی", "phone": "123"})
        self.assertEqual(self.post(data).status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_no_recipient_means_the_customer(self):
        self.post(payload([{"product": self.a.id, "quantity": 1}]))
        self.assertFalse(Order.objects.get().has_other_recipient)

    def test_guest_checkout_creates_order(self):
        r = self.post(payload([{"product": self.a.id, "quantity": 2}, {"product": self.b.id, "quantity": 1}]))
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        order = Order.objects.get()
        self.assertEqual(order.number, str(999 + order.pk))  # internal, sequential
        self.assertEqual(body["order"]["number"], order.public_id)  # what the customer sees
        self.assertRegex(order.public_id, r"^[A-HJ-KM-NP-Z2-9]{8}$")
        self.assertNotIn(f'"{order.number}"', r.content.decode())
        self.assertEqual(body["order"]["status"], "pending_payment")
        self.assertEqual(body["order"]["subtotal"], 2 * 80000 + 50000)
        self.assertEqual(body["order"]["total"], 210000)
        self.assertEqual(body["order"]["items_count"], 3)
        self.assertEqual(len(body["order"]["items"]), 2)
        self.assertTrue(body["access_token"])
        user = User.objects.get(phone="09123456789")
        self.assertFalse(user.phone_verified)
        self.assertEqual(order.user, user)

    def test_stock_is_reserved(self):
        self.post(payload([{"product": self.a.id, "quantity": 5}]))
        self.a.refresh_from_db()
        self.assertEqual(self.a.stock, 0)
        r = self.post(payload([{"product": self.a.id, "quantity": 1}]))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["items"][0]["code"], "out_of_stock")
        self.assertEqual(Order.objects.count(), 1)

    def test_cart_problems_listed_and_nothing_created(self):
        inactive = product("off", status=Product.Status.INACTIVE)
        r = self.post(
            payload(
                [
                    {"product": self.a.id, "quantity": 9},
                    {"product": inactive.id, "quantity": 1},
                    {"product": self.b.id, "quantity": 1},
                ]
            )
        )
        self.assertEqual(r.status_code, 400)
        codes = {(p["product"], p["code"]) for p in r.json()["items"]}
        self.assertEqual(codes, {(self.a.id, "insufficient_stock"), (inactive.id, "unavailable")})
        self.assertEqual(Order.objects.count(), 0)
        self.b.refresh_from_db()
        self.assertEqual(self.b.stock, 3)

    def test_stale_price_blocks_order(self):
        r = self.post(payload([{"product": self.a.id, "quantity": 1, "price": 100000}]))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["items"][0]["code"], "price_changed")

    def test_client_cannot_set_price(self):
        r = self.post(payload([{"product": self.b.id, "quantity": 1}]))
        self.assertEqual(r.json()["order"]["items"][0]["unit_price"], 50000)

    def test_signed_in_uses_account_phone(self):
        user = User.objects.create_user("09350000000", phone_verified=True)
        self.client.force_login(user)
        r = self.post(payload([{"product": self.b.id, "quantity": 1}]))
        self.assertEqual(r.status_code, 201, r.content)
        order = Order.objects.get()
        self.assertEqual(order.user, user)
        self.assertEqual(order.phone, "09350000000")
        self.assertEqual(r.json()["order"]["customer"]["phone"], "09350000000")
        self.assertEqual(User.objects.count(), 1)

    def test_validation_errors(self):
        items = [{"product": self.b.id, "quantity": 1}]
        r = self.post(payload(items, customer={"first_name": "a", "last_name": "b", "phone": "123"}))
        self.assertEqual(r.json()["customer"]["phone"], ["شماره موبایل معتبر نیست."])
        no_phone = payload(items, customer={"first_name": "a", "last_name": "b"})
        self.assertEqual(self.post(no_phone).status_code, 400)
        bad_postal = payload(items, shipping={**location(), "address": "a", "postal_code": "12"})
        self.assertEqual(self.post(bad_postal).json()["shipping"]["postal_code"], ["کد پستی باید ۱۰ رقم باشد."])
        self.assertEqual(self.post(payload([])).status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_persian_digits_accepted(self):
        data = payload(
            [{"product": self.b.id, "quantity": 1}],
            customer={"first_name": "a", "last_name": "b", "phone": "۰۹۱۲۳۴۵۶۷۸۹"},
            shipping={**location(), "address": "a", "postal_code": "۱۲۳۴۵۶۷۸۹۰"},
        )
        self.assertEqual(self.post(data).status_code, 201)
        order = Order.objects.get()
        self.assertEqual((order.phone, order.postal_code), ("09123456789", "1234567890"))

    def test_postal_code_is_optional(self):
        items = [{"product": self.b.id, "quantity": 1}]
        no_postal = {**location(), "address": "a"}
        self.assertEqual(self.post(payload(items, shipping=no_postal)).status_code, 201)
        self.assertEqual(Order.objects.get().postal_code, "")
        blank = {**location(), "address": "a", "postal_code": ""}
        self.assertEqual(self.post(payload(items, shipping=blank)).status_code, 201)

    def test_order_keeps_location_snapshot(self):
        r = self.post(payload([{"product": self.b.id, "quantity": 1}]))
        order = Order.objects.get()
        self.assertEqual((order.province, order.city), ("تهران", "تهران"))
        self.assertEqual(order.city_ref.name, "تهران")
        self.assertEqual(r.json()["order"]["shipping"]["city"], "تهران")

    def test_city_must_belong_to_province(self):
        other = City.objects.get(province__name="اصفهان", name="اصفهان")
        shipping = {**location(), "city": other.id, "address": "a"}
        r = self.post(payload([{"product": self.b.id, "quantity": 1}], shipping=shipping))
        self.assertEqual(r.status_code, 400)
        self.assertIn("city", r.json()["shipping"])
        bad = {"province": 999999, "city": 999999, "address": "a"}
        r = self.post(payload([{"product": self.b.id, "quantity": 1}], shipping=bad))
        self.assertEqual(r.json()["shipping"]["province"], ["استان نامعتبر است."])
        self.assertEqual(Order.objects.count(), 0)

    def test_requires_csrf(self):
        r = self.post(payload([{"product": self.b.id, "quantity": 1}]), client=Client(enforce_csrf_checks=True))
        self.assertEqual(r.status_code, 403)

    def test_phone_rate_limit(self):
        user = User.objects.create_user("09123456789")
        for _ in range(10):
            make_order(user)
        r = self.post(payload([{"product": self.b.id, "quantity": 1}]))
        self.assertEqual(r.status_code, 429)

    def test_ip_rate_limit(self):
        p = product("many", stock=500)
        codes = []
        for n in range(21):
            customer = {"first_name": "a", "last_name": "b", "phone": f"0912000{n:04d}"}
            codes.append(self.post(payload([{"product": p.id, "quantity": 1}], customer=customer)).status_code)
        self.assertEqual(codes[:20], [201] * 20)
        self.assertEqual(codes[20], 429)

    def test_cancel_returns_stock(self):
        self.post(payload([{"product": self.a.id, "quantity": 4}]))
        order = Order.objects.get()
        cancel_order(order)
        self.a.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual((self.a.stock, order.status), (5, "cancelled"))
        with self.assertRaises(ValueError):
            cancel_order(order)

    def test_order_survives_product_deletion(self):
        self.post(payload([{"product": self.b.id, "quantity": 1}]))
        self.b.delete()
        item = Order.objects.get().items.get()
        self.assertIsNone(item.product)
        self.assertEqual(item.name, "b")


class OrderReadTests(TestCase):
    def setUp(self):
        cache.clear()
        self.p = product("p", price=1000, stock=10)
        r = self.client.post(
            CHECKOUT, payload([{"product": self.p.id, "quantity": 2}]), content_type="application/json"
        )
        self.token = r.json()["access_token"]
        self.order = Order.objects.get()
        self.url = f"/api/orders/{self.order.public_id}/"
        self.owner = self.order.user

    def test_token_gives_public_view_only(self):
        r = self.client.get(self.url, {"token": self.token})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        for hidden in ("customer", "shipping", "note", "payment"):
            self.assertNotIn(hidden, body)
        self.assertEqual(body["items"][0]["quantity"], 2)
        self.assertEqual(body["status_label"], "در انتظار پرداخت")

    def test_no_or_wrong_token_is_404(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get(self.url, {"token": "nope"}).status_code, 404)
        self.assertEqual(self.client.get("/api/orders/NC-999999/", {"token": self.token}).status_code, 404)

    def test_expired_token_is_404(self):
        Order.objects.update(access_token_expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.get(self.url, {"token": self.token}).status_code, 404)

    def test_public_tracking_only_returns_current_status(self):
        self.order.public_id = "K3J9XQ2M"
        self.order.save(update_fields=["public_id"])
        url = "/api/orders/track/"
        params = {"number": " k۳j٩xq۲m "}
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "pending_payment", "status_label": "در انتظار پرداخت"})
        self.assertIn("no-store", response["Cache-Control"])

        Order.objects.filter(pk=self.order.pk).update(status=Order.Status.SHIPPED)
        self.client.force_login(self.owner)
        response = self.client.get(url, params)
        self.assertEqual(response.json(), {"status": "shipped", "status_label": "ارسال‌شده"})

    def test_public_tracking_rejects_invalid_and_unknown_codes(self):
        url = "/api/orders/track/"
        for params in ({}, {"number": self.order.number}, {"number": "00000000"}):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(url, params).status_code, 400)
        unknown = "ABCDEFGH" if self.order.public_id != "ABCDEFGH" else "HGFEDCBA"
        self.assertEqual(self.client.get(url, {"number": unknown}).status_code, 404)

    def test_public_tracking_throttles_repeated_requests(self):
        url = "/api/orders/track/"
        for _ in range(30):
            self.assertEqual(self.client.get(url).status_code, 400)
        self.assertEqual(self.client.get(url).status_code, 429)

    def test_owner_sees_full_order(self):
        self.client.force_login(self.owner)
        body = self.client.get(self.url).json()
        self.assertEqual(body["customer"]["phone"], "09123456789")
        self.assertEqual(body["shipping"]["city"], "تهران")
        self.assertIsNone(body["payment"])

    def test_other_user_gets_404(self):
        self.client.force_login(User.objects.create_user("09350000000", phone_verified=True))
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_list_requires_login_and_is_scoped(self):
        self.assertEqual(self.client.get("/api/orders/").status_code, 401)
        self.assertEqual(self.client.get("/api/orders/", {"token": self.token}).status_code, 401)
        self.client.force_login(User.objects.create_user("09350000000", phone_verified=True))
        self.assertEqual(self.client.get("/api/orders/").json()["count"], 0)
        self.client.force_login(self.owner)
        data = self.client.get("/api/orders/").json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["number"], self.order.public_id)
        self.assertEqual(data["results"][0]["items_count"], 2)
        self.assertEqual(data["results"][0]["items_preview"], [{"name": self.p.name, "image_url": None}])

    def test_list_includes_previews_for_all_distinct_items(self):
        first_item = self.order.items.get()
        first_item.image = "products/example.webp"
        first_item.save(update_fields=["image"])
        self.order.items.create(product=self.p, name="duplicate", quantity=1, unit_price=1000)
        self.order.items.create(name="legacy A", slug="legacy-a", quantity=1, unit_price=1000)
        self.order.items.create(name="legacy A", slug="legacy-a", quantity=1, unit_price=1000)
        self.order.items.create(name="legacy B", quantity=1, unit_price=1000)
        self.order.items.create(name="legacy B", quantity=1, unit_price=1000)
        self.order.items.create(name="legacy C", quantity=1, unit_price=1000)
        self.order.items.create(name="legacy D", quantity=1, unit_price=1000)
        self.client.force_login(self.owner)

        summary = self.client.get("/api/orders/").json()["results"][0]
        self.assertEqual(summary["items_count"], 9)
        self.assertEqual(summary["items_preview"], [
            {"name": self.p.name, "image_url": first_item.image_url},
            {"name": "legacy A", "image_url": None},
            {"name": "legacy B", "image_url": None},
            {"name": "legacy C", "image_url": None},
            {"name": "legacy D", "image_url": None},
        ])

    def test_active_order_requires_login_and_returns_only_an_active_order(self):
        self.assertEqual(self.client.get(ACTIVE_ORDER).status_code, 401)
        self.client.force_login(User.objects.create_user("09350000000", phone_verified=True))
        self.assertIsNone(self.client.get(ACTIVE_ORDER).json()["order"])

        self.client.force_login(self.owner)
        body = self.client.get(ACTIVE_ORDER).json()["order"]
        self.assertEqual(body["number"], self.order.public_id)
        self.assertEqual(body["items_count"], 2)

        self.order.status = Order.Status.CANCELLED
        self.order.save(update_fields=["status"])
        self.assertIsNone(self.client.get(ACTIVE_ORDER).json()["order"])

    def test_shipped_order_is_active_for_three_days_only(self):
        self.client.force_login(self.owner)
        self.order.status = Order.Status.SHIPPED
        self.order.shipped_at = timezone.now() - timedelta(days=2, hours=23)
        self.order.save(update_fields=["status", "shipped_at"])
        self.assertEqual(self.client.get(ACTIVE_ORDER).json()["order"]["number"], self.order.public_id)

        self.order.shipped_at = timezone.now() - timedelta(days=3, minutes=1)
        self.order.save(update_fields=["shipped_at"])
        self.assertIsNone(self.client.get(ACTIVE_ORDER).json()["order"])

    def test_advance_to_shipped_records_the_time(self):
        self.order.status = Order.Status.PROCESSING
        self.order.save(update_fields=["status"])
        advance_order(self.order, Order.Status.SHIPPED)
        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.shipped_at)

    def test_token_is_not_stored_in_clear(self):
        self.assertNotEqual(self.order.access_token_hash, self.token)
        self.assertNotIn(self.token, str(list(Order.objects.values())))


class OrderCancellationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.product = product("cancel", stock=10)
        response = self.client.post(
            CHECKOUT, payload([{"product": self.product.id, "quantity": 2}]), content_type="application/json"
        )
        self.order = Order.objects.get()
        self.token = response.json()["access_token"]
        self.url = f"/api/orders/{self.order.public_id}/cancel/"

    def cancel(self, token=None):
        data = {"access_token": token} if token else {}
        return self.client.post(self.url, data, content_type="application/json")

    def test_owner_cancellation_can_be_retried_without_restocking_twice(self):
        self.client.force_login(self.order.user)
        for _ in range(2):
            response = self.cancel()
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(response.json()["status"], Order.Status.CANCELLED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_guest_can_cancel_with_valid_token_without_receiving_private_details(self):
        response = self.cancel(self.token)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], Order.Status.CANCELLED)
        self.assertNotIn("customer", response.json())

    def test_guest_token_is_required_and_must_be_valid(self):
        self.assertEqual(self.cancel().status_code, 404)
        self.assertEqual(self.cancel("invalid").status_code, 404)
        Order.objects.update(access_token_expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.cancel(self.token).status_code, 404)
        self.client.force_login(User.objects.create_user("09350000000", phone_verified=True))
        self.assertEqual(self.cancel().status_code, 404)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_paid_order_cannot_be_cancelled(self):
        Order.objects.update(status=Order.Status.PAID)
        self.assertEqual(self.cancel(self.token).status_code, 409)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_cancellation_requires_csrf(self):
        strict = Client(enforce_csrf_checks=True)
        response = strict.post(self.url, {"access_token": self.token}, content_type="application/json")
        self.assertEqual(response.status_code, 403)
