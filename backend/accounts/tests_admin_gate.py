import time

from django.test import TestCase, override_settings

from .admin_gate import STAMP
from .models import User

PW = "correct-horse-1"


# Independent of the developer's .env (which may set ADMIN_GATE_ENABLED=False for local work).
@override_settings(ADMIN_GATE_ENABLED=True, ADMIN_GATE_MINUTES=60, ADMIN_GATE_MAX_FAILS=5)
class AdminGateTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser("09120000001", PW)
        self.customer = User.objects.create_user("09123456789", phone_verified=True)

    def test_anonymous_and_customers_get_404_everywhere(self):
        for path in ("/admin/", "/admin/login/", "/admin/orders/order/", "/admin/nothing/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        self.client.force_login(self.customer)
        for path in ("/admin/", "/admin/login/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        self.assertEqual(self.client.post("/admin/", {"password": PW}).status_code, 404)

    def test_staff_without_password_step_sees_the_gate_not_the_panel(self):
        self.client.force_login(self.staff)
        r = self.client.get("/admin/")
        self.assertEqual(r.status_code, 200)
        self.assertIn('type="password"', r.content.decode())
        self.assertNotIn("Django", r.content.decode())
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_correct_password_opens_the_panel(self):
        self.client.force_login(self.staff)
        r = self.client.post("/admin/", {"password": PW})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertIn("admin", self.client.get("/admin/").content.decode().lower())
        self.assertNotIn('name="password"', self.client.get("/admin/").content.decode())

    def test_wrong_password_is_rejected_and_limited(self):
        self.client.force_login(self.staff)
        for _ in range(5):
            r = self.client.post("/admin/", {"password": "nope"})
            self.assertIn("درست نیست", r.content.decode())
        locked = self.client.post("/admin/", {"password": PW})  # even the right one is refused now
        self.assertEqual(locked.status_code, 429)
        self.assertNotIn(STAMP, self.client.session)

    def test_stamp_expires(self):
        self.client.force_login(self.staff)
        self.client.post("/admin/", {"password": PW})
        session = self.client.session
        session[STAMP] = time.time() - 61 * 60
        session.save()
        self.assertIn('name="password"', self.client.get("/admin/").content.decode())

    def test_user_without_usable_password_cannot_pass(self):
        staff = User.objects.create_user("09120000002", is_staff=True)
        self.client.force_login(staff)
        r = self.client.post("/admin/", {"password": ""})
        self.assertNotEqual(r.status_code, 302)

    def test_post_requires_csrf(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.staff)
        self.assertEqual(strict.post("/admin/", {"password": PW}).status_code, 403)

    def test_inactive_staff_gets_404(self):
        self.client.force_login(self.staff)
        User.objects.filter(pk=self.staff.pk).update(is_active=False)
        self.assertEqual(self.client.get("/admin/").status_code, 404)

    @override_settings(ADMIN_GATE_ENABLED=False)
    def test_gate_can_be_disabled_for_local_work(self):
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
