import csv
import io

from django.test import TestCase, override_settings

from accounts.models import User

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
        self.act("mark_delivered", order)
        order.refresh_from_db()
        self.assertEqual(order.status, "delivered")

    def test_cannot_ship_unpaid_or_go_backwards(self):
        unpaid = make_order(self.customer)
        self.act("mark_shipped", unpaid)
        unpaid.refresh_from_db()
        self.assertEqual(unpaid.status, "pending_payment")
        delivered = make_order(self.customer, status="delivered")
        self.act("mark_processing", delivered)
        delivered.refresh_from_db()
        self.assertEqual(delivered.status, "delivered")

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
