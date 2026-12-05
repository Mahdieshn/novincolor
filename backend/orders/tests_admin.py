import csv
import io

from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import User

from .invoice import TEHRAN
from .models import Order
from .tests_checkout import make_order


@override_settings(ADMIN_GATE_ENABLED=True)
class OrderAdminActionTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser("09120000001", "pw12345!x")
        self.client.force_login(self.staff)
        self.client.post("/admin/", {"password": "pw12345!x"})  # second step of the admin gate
        self.customer = User.objects.create_user("09123456789", phone_verified=True)

    def act(self, action, *orders):
        return self.client.post(
            "/admin/orders/order/",
            {"action": action, "_selected_action": [o.pk for o in orders]},
            follow=True,
        )

    def test_walks_through_the_steps_in_order(self):
        order = make_order(self.customer, status="paid")
        self.act("mark_processing", order)
        order.refresh_from_db()
        self.assertEqual(order.status, "processing")
        self.act("mark_shipped", order)
        order.refresh_from_db()
        self.assertEqual(order.status, "shipped")

    def test_cannot_ship_unpaid_or_go_backwards(self):
        unpaid = make_order(self.customer)
        self.act("mark_shipped", unpaid)
        unpaid.refresh_from_db()
        self.assertEqual(unpaid.status, "pending_payment")
        shipped = make_order(self.customer, status="shipped")
        self.act("mark_processing", shipped)
        shipped.refresh_from_db()
        self.assertEqual(shipped.status, "shipped")

    def test_status_is_not_editable_in_the_form(self):
        order = make_order(self.customer)
        r = self.client.get(f"/admin/orders/order/{order.pk}/change/")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('name="status"', r.content.decode())

    def test_csv_export(self):
        order = make_order(self.customer, first_name="=cmd", status="paid")
        r = self.act("export_csv", order)
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        text = r.content.decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][0], order.number)
        self.assertEqual(rows[1][3], "'=cmd")  # formula injection is neutralised
        self.assertEqual(rows[1][5], "09123456789")

    def test_orders_cannot_be_added_or_deleted(self):
        self.assertEqual(self.client.get("/admin/orders/order/add/").status_code, 403)
        order = make_order(self.customer)
        self.assertEqual(self.client.get(f"/admin/orders/order/{order.pk}/delete/").status_code, 403)
        self.assertTrue(Order.objects.filter(pk=order.pk).exists())


@override_settings(ADMIN_GATE_ENABLED=True)
class OrderInvoiceTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser("09120000001", "pw12345!x")
        self.client.force_login(self.staff)
        self.client.post("/admin/", {"password": "pw12345!x"})
        self.customer = User.objects.create_user("09123456789", phone_verified=True)

    def test_invoice_shows_customer_code_not_internal_number(self):
        order = make_order(self.customer, status="paid", subtotal=150000, shipping_cost=0, total=150000)
        order.items.create(name="رنگ اکریلیک", unit_price=150000, quantity=1)
        r = self.client.get(f"/admin/orders/order/{order.pk}/invoice/")
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn(order.public_id, html)
        self.assertIn("رنگ اکریلیک", html)
        self.assertIn("۱۵۰٬۰۰۰", html)
        self.assertNotIn(f">{order.number}<", html)  # the internal number never reaches the customer

    def test_invoice_requires_staff(self):
        order = make_order(self.customer)
        self.client.logout()
        r = self.client.get(f"/admin/orders/order/{order.pk}/invoice/")
        self.assertEqual(r.status_code, 404)  # the admin gate hides /admin/ from everyone else

    def test_change_page_has_invoice_button(self):
        order = make_order(self.customer)
        r = self.client.get(f"/admin/orders/order/{order.pk}/change/")
        self.assertContains(r, f"/admin/orders/order/{order.pk}/invoice/")


@override_settings(ADMIN_GATE_ENABLED=True)
class SalesReportTests(TestCase):
    URL = "/admin/orders/order/report/"

    def setUp(self):
        from catalog.models import Brand, Category, Product

        self.staff = User.objects.create_superuser("09120000001", "pw12345!x")
        self.client.force_login(self.staff)
        self.client.post("/admin/", {"password": "pw12345!x"})
        customer = User.objects.create_user("09123456789", phone_verified=True)
        brand = Brand.objects.create(name="برند الف", slug="b-a")
        self.cat = Category.objects.create(name="رنگ", slug="paint")
        self.p1 = Product.objects.create(name="اکریلیک", slug="acr", price=1000, brand=brand)
        self.p1.categories.add(self.cat)
        self.p2 = Product.objects.create(name="قلم‌مو", slug="brush", price=500)
        self.brand = brand
        self.paid = make_order(customer, status="paid", subtotal=3500, total=3500)
        self.paid.items.create(product=self.p1, name="اکریلیک", unit_price=1000, quantity=3)
        self.paid.items.create(product=self.p2, name="قلم‌مو", unit_price=500, quantity=1)
        self.unpaid = make_order(customer, subtotal=1000, total=1000)
        self.unpaid.items.create(product=self.p1, name="اکریلیک", unit_price=1000, quantity=1)
        Order.objects.filter(pk=self.unpaid.pk).update(created_at=self.paid.created_at)

    def run_report(self, **over):
        day = timezone.localdate(self.paid.created_at, TEHRAN).isoformat()
        params = {"go": 1, "date_from": day, "date_to": day, "scope": "all", "status": "sold", **over}
        return self.client.get(self.URL, params)

    def test_form_page_and_changelist_link(self):
        self.assertEqual(self.client.get(self.URL).status_code, 200)
        self.assertContains(self.client.get("/admin/orders/order/"), self.URL)

    def test_all_orders_skips_unpaid_by_default(self):
        html = self.run_report().content.decode()
        self.assertIn("جمع فروش", html)
        self.assertIn("۳٬۵۰۰", html)
        self.assertIn(self.paid.public_id, html)
        self.assertNotIn(self.unpaid.public_id, html)

    def test_status_all_includes_unpaid(self):
        html = self.run_report(status="all").content.decode()
        self.assertIn(self.unpaid.public_id, html)
        self.assertIn("۴٬۵۰۰", html)

    def test_scope_counts_only_matching_items(self):
        html = self.run_report(scope="product", product=self.p2.pk).content.decode()
        self.assertIn("۵۰۰", html)
        self.assertNotIn("اکریلیک", html)
        html = self.run_report(scope="category", category=self.cat.pk).content.decode()
        self.assertIn("۳٬۰۰۰", html)
        self.assertNotIn("قلم‌مو", html)
        html = self.run_report(scope="brand", brand=self.brand.pk).content.decode()
        self.assertIn("۳٬۰۰۰", html)

    def test_jalali_dates_and_empty_range(self):
        r = self.run_report(date_from="1300/01/01", date_to="1300/01/05")
        self.assertContains(r, "سفارشی با این شرایط پیدا نشد")

    def test_invalid_input_shows_form_again(self):
        r = self.run_report(date_from="xx", scope="product")
        self.assertContains(r, "errorlist")

    def test_requires_staff(self):
        self.client.logout()
        self.assertEqual(self.run_report().status_code, 404)


class JalaliRoundTripTests(TestCase):
    def test_round_trip(self):
        from .invoice import gregorian_to_jalali, jalali_to_gregorian

        self.assertEqual(jalali_to_gregorian(1404, 1, 1), (2025, 3, 21))
        for g in [(2024, 3, 20), (2026, 11, 13), (2030, 12, 31), (2000, 2, 29)]:
            self.assertEqual(jalali_to_gregorian(*gregorian_to_jalali(*g)), g)


class JalaliTests(TestCase):
    def test_known_dates(self):
        from .invoice import gregorian_to_jalali

        self.assertEqual(gregorian_to_jalali(2025, 3, 21), (1404, 1, 1))
        self.assertEqual(gregorian_to_jalali(2026, 11, 13), (1405, 8, 22))
