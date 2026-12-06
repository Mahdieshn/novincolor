from datetime import timedelta
from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import User
from catalog.models import Product
from core.models import City

from .models import Order, Payment
from .payments import Gateway, GatewayError, PayStart, REGISTRY, VerifyResult

CHECKOUT = "/api/checkout/"


class FailingGateway(Gateway):
    code = "broken"

    def start(self, payment, callback_url):
        raise GatewayError("down")

    def payment_id(self, params):
        return int(params["payment"])

    def verify(self, payment, params):
        raise GatewayError("down")


def place_order(client, quantity=1, stock=10):
    p = Product.objects.create(name="p", slug="p", price=100000, stock=stock)
    r = client.post(
        CHECKOUT,
        {
            "items": [{"product": p.id, "quantity": quantity}],
            "customer": {"first_name": "علی", "last_name": "رضایی", "phone": "09123456789"},
            "shipping": {
                "province": City.objects.get(name="تهران", province__name="تهران").province_id,
                "city": City.objects.get(name="تهران", province__name="تهران").id,
                "address": "خیابان",
                "postal_code": "1234567890",
            },
        },
        content_type="application/json",
    )
    body = r.json()
    return Order.objects.get(public_id=body["order"]["number"]), body["access_token"], p


@override_settings(DEBUG=True, PAYMENT_GATEWAYS=["dev"])
class PaymentFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.order, self.token, self.product = place_order(self.client)
        self.pay_url = f"/api/orders/{self.order.public_id}/pay/"

    def pay(self, **over):
        data = {"gateway": "dev", "access_token": self.token}
        data.update(over)
        return self.client.post(self.pay_url, data, content_type="application/json")

    def callback(self, payment_id, result):
        return self.client.get("/api/payments/callback/dev/", {"payment": payment_id, "result": result})

    def cancel(self, token):
        return self.client.post(
            f"/api/orders/{self.order.public_id}/cancel/", {"access_token": token}, content_type="application/json"
        )

    def test_pay_returns_redirect_instructions(self):
        r = self.pay()
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual(body["method"], "GET")
        self.assertTrue(body["url"].startswith("/api/payments/dev-bank/?payment="))
        self.assertEqual(body["fields"], {})
        payment = Payment.objects.get()
        self.assertEqual((payment.status, payment.amount, payment.order), ("initiated", 100000, self.order))

    def test_full_success_flow(self):
        self.pay()
        payment = Payment.objects.get()
        r = self.callback(payment.pk, "ok")
        self.assertEqual(r.status_code, 302)
        location = urlparse(r["Location"])
        self.assertEqual(location.path, "/payment/result")
        query = parse_qs(location.query)
        self.assertEqual((query["status"], query["order"]), (["success"], [self.order.public_id]))
        self.order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(self.order.status, "paid")
        self.assertIsNotNone(self.order.paid_at)
        self.assertEqual(payment.status, "succeeded")
        # The token in the redirect can read the order, and now shows the payment status.
        detail = self.client.get(f"/api/orders/{self.order.public_id}/", {"token": query["token"][0]})
        self.assertEqual(detail.json()["status"], "paid")

    def test_owner_detail_shows_payment(self):
        self.pay()
        self.callback(Payment.objects.get().pk, "ok")
        self.client.force_login(self.order.user)
        body = self.client.get(f"/api/orders/{self.order.public_id}/").json()
        self.assertEqual(body["payment"]["gateway"], "dev")
        self.assertTrue(body["payment"]["reference"])

    def test_failed_payment_can_be_retried(self):
        self.pay()
        first = Payment.objects.get()
        r = self.callback(first.pk, "fail")
        query = parse_qs(urlparse(r["Location"]).query)
        self.assertEqual(query["status"], ["failed"])
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "pending_payment")
        # The callback issued a new token (the old one no longer works); retry with the one from the redirect.
        self.assertEqual(self.pay().status_code, 404)
        self.assertEqual(self.pay(access_token=query["token"][0]).status_code, 200)
        second = Payment.objects.exclude(pk=first.pk).get()
        self.callback(second.pk, "ok")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "paid")

    def test_customer_can_cancel_immediately_after_open_payment_fails(self):
        self.assertEqual(self.pay().status_code, 200)
        blocked = self.cancel(self.token)
        self.assertEqual(blocked.status_code, 409)
        self.assertGreater(blocked.json()["retry_after"], 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 9)

        response = self.callback(Payment.objects.get().pk, "fail")
        token = parse_qs(urlparse(response["Location"]).query)["token"][0]
        self.assertEqual(self.cancel(token).status_code, 200)
        self.assertEqual(self.pay(access_token=token).status_code, 409)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_customer_can_cancel_old_open_payment_without_waiting_for_the_timer(self):
        self.assertEqual(self.pay().status_code, 200)
        Payment.objects.update(created_at=timezone.now() - timedelta(minutes=59))
        blocked = self.cancel(self.token)
        self.assertEqual(blocked.status_code, 409)
        self.assertLessEqual(blocked.json()["retry_after"], 60)

        Payment.objects.update(created_at=timezone.now() - timedelta(minutes=61))
        self.assertEqual(self.cancel(self.token).status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

        payment = Payment.objects.get()
        self.callback(payment.pk, "ok")
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertTrue(payment.needs_refund)
        self.assertEqual(self.order.status, Order.Status.CANCELLED)

    def test_callback_is_idempotent(self):
        self.pay()
        payment = Payment.objects.get()
        self.callback(payment.pk, "ok")
        paid_at = Order.objects.get().paid_at
        self.callback(payment.pk, "ok")
        self.callback(payment.pk, "fail")  # a late, contradicting callback changes nothing
        self.assertEqual(Order.objects.get().paid_at, paid_at)
        self.assertEqual(Payment.objects.get().status, "succeeded")

    def test_unknown_payment_redirects_failed(self):
        r = self.callback(99999, "ok")
        self.assertEqual(parse_qs(urlparse(r["Location"]).query), {"status": ["failed"]})
        self.assertEqual(self.client.get("/api/payments/callback/dev/").status_code, 302)

    def test_callback_for_unknown_gateway_is_404(self):
        self.assertEqual(self.client.get("/api/payments/callback/nope/").status_code, 404)

    def test_pay_needs_owner_or_token(self):
        self.assertEqual(self.pay(access_token="").status_code, 404)
        self.assertEqual(self.pay(access_token="wrong").status_code, 404)
        self.assertEqual(self.client.post("/api/orders/NC-1/pay/", {"gateway": "dev"}, content_type="application/json").status_code, 404)
        self.client.force_login(self.order.user)
        self.assertEqual(self.pay(access_token="").status_code, 200)

    def test_unknown_gateway_is_400(self):
        self.assertEqual(self.pay(gateway="saderat").status_code, 400)

    @override_settings(DEBUG=False, PAYMENT_GATEWAYS=["saderat", " kish", "saderat", "dev", "unknown"])
    def test_guest_can_list_active_gateways(self):
        response = self.client.get("/api/payments/gateways/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [
            {"code": "saderat", "label": "بانک صادرات"},
            {"code": "kish", "label": "ایران‌کیش"},
        ])
        self.assertIn("no-store", response["Cache-Control"])

    @override_settings(PAYMENT_GATEWAYS=[])
    def test_automatic_payment_with_no_active_gateway(self):
        self.assertEqual(self.client.get("/api/payments/gateways/").json(), [])
        response = self.client.post(self.pay_url, {"access_token": self.token}, content_type="application/json")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Payment.objects.exists())

    @override_settings(DEBUG=False, PAYMENT_GATEWAYS=["saderat", "kish"])
    def test_automatic_gateway_rotates_per_order_and_allows_manual_override(self):
        self.client.force_login(self.order.user)

        def pay(order, **body):
            response = self.client.post(f"/api/orders/{order.public_id}/pay/", body, content_type="application/json")
            self.assertEqual(response.status_code, 200, response.content)
            return order.payments.latest("id").gateway

        def new_order():
            return Order.objects.create(user=self.order.user, subtotal=100_000, total=100_000)

        start = PayStart(method="POST", url="https://bank.example/pay")
        with patch.object(REGISTRY["saderat"], "start", return_value=start), patch.object(REGISTRY["kish"], "start", return_value=start):
            self.assertEqual(pay(self.order), "saderat")
            self.assertEqual(pay(self.order, gateway="kish"), "kish")
            self.assertEqual(pay(self.order), "saderat")
            self.assertEqual(pay(new_order()), "kish")
            self.assertEqual(pay(new_order()), "saderat")
            with override_settings(PAYMENT_GATEWAYS=["kish"]):
                self.assertEqual(pay(self.order), "kish")

    @override_settings(DEBUG=False, PAYMENT_GATEWAYS=["kish"])
    def test_existing_payment_can_settle_after_gateway_is_disabled(self):
        payment = Payment.objects.create(order=self.order, gateway="saderat", amount=self.order.total)
        with patch.object(REGISTRY["saderat"], "verify", return_value=VerifyResult(ok=True, reference="123")):
            response = self.client.get("/api/payments/callback/saderat/", {"invoiceid": payment.pk})
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_gateway, "saderat")
        self.assertEqual(self.order.status, Order.Status.PAID)

    @override_settings(DEBUG=False, PAYMENT_GATEWAYS=["saderat", "dev"])
    def test_production_simulation_is_private_and_never_settles_an_order(self):
        owner = self.order.user
        simulation_url = f"/api/payments/simulation/?order={self.order.public_id}"
        gateways_url = "/api/payments/gateways/"

        with override_settings(PAYMENT_DEV_USER_ID=owner.pk):
            self.assertEqual(self.client.get(gateways_url).json(), [{"code": "saderat", "label": "بانک صادرات"}])
            self.assertEqual(self.pay().status_code, 400)  # a valid guest token does not allow simulation
            self.assertEqual(self.client.get(simulation_url).status_code, 404)

            other = User.objects.create_user(phone="09123456780")
            self.client.force_login(other)
            self.assertEqual(self.client.get(gateways_url).json(), [{"code": "saderat", "label": "بانک صادرات"}])
            self.assertEqual(self.client.get(simulation_url).status_code, 404)

            self.client.force_login(owner)
            self.assertEqual(self.client.get(gateways_url).json()[-1], {
                "code": "dev", "label": "درگاه آزمایشی", "manual_only": True,
            })
            another_order = Order.objects.create(user=other, subtotal=100_000, total=100_000)
            self.assertEqual(self.client.get("/api/payments/simulation/", {"order": another_order.public_id}).status_code, 404)
            other_pay_url = f"/api/orders/{another_order.public_id}/pay/"
            self.assertEqual(self.client.post(
                other_pay_url, {"gateway": "dev", "access_token": another_order.issue_access_token()},
                content_type="application/json",
            ).status_code, 400)

            response = self.pay()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"method": "GET", "url": simulation_url, "fields": {}})
            self.assertContains(self.client.get(simulation_url), "شبیه‌سازی پرداخت موفق")
            self.assertContains(self.client.get(simulation_url + "&result=ok"), "پرداخت موفق شبیه‌سازی شد.")
            self.assertContains(self.client.get(simulation_url + "&result=fail"), "پرداخت ناموفق شبیه‌سازی شد.")
            self.assertEqual(self.client.get("/api/payments/callback/dev/").status_code, 404)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING_PAYMENT)
        self.assertFalse(self.order.automatic_payment_gateway)
        self.assertFalse(Payment.objects.exists())
        self.assertEqual(self.client.get(simulation_url).status_code, 404)

    @override_settings(DEBUG=False, PAYMENT_GATEWAYS=["dev", "saderat"])
    def test_production_simulation_is_excluded_from_automatic_assignment(self):
        self.client.force_login(self.order.user)
        with override_settings(PAYMENT_DEV_USER_ID=self.order.user_id), patch.object(
            REGISTRY["saderat"], "start", return_value=PayStart(method="POST", url="https://bank.example/pay"),
        ):
            response = self.client.post(self.pay_url, {}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Payment.objects.get().gateway, "saderat")

    def test_paid_order_is_not_payable_again(self):
        self.pay()
        r = self.callback(Payment.objects.get().pk, "ok")
        new_token = parse_qs(urlparse(r["Location"]).query)["token"][0]
        self.assertEqual(self.pay(access_token=new_token).status_code, 409)

    def test_cancelled_order_is_not_payable(self):
        Order.objects.update(status="cancelled")
        self.assertEqual(self.pay().status_code, 409)

    def test_money_for_a_cancelled_order_is_flagged_for_refund(self):
        self.pay()
        Order.objects.update(status="cancelled")  # cancelled while the customer was at the bank
        with self.assertLogs("orders.payment_flow", level="ERROR"):
            self.callback(Payment.objects.get().pk, "ok")
        payment = Payment.objects.get()
        self.assertEqual((payment.status, payment.needs_refund), ("succeeded", True))
        self.assertEqual(Order.objects.get().status, "cancelled")

    def test_normal_payment_is_not_flagged(self):
        self.pay()
        self.callback(Payment.objects.get().pk, "ok")
        self.assertFalse(Payment.objects.get().needs_refund)

    def test_dev_gateway_disabled_without_debug(self):
        with override_settings(DEBUG=False):
            self.assertEqual(self.pay().status_code, 400)
            self.assertEqual(self.client.get("/api/payments/callback/dev/").status_code, 404)
            self.assertEqual(self.client.get("/api/payments/dev-bank/?payment=1").status_code, 404)

    def test_gateway_down_gives_502(self):
        REGISTRY["broken"] = FailingGateway
        self.addCleanup(REGISTRY.pop, "broken")
        with override_settings(PAYMENT_GATEWAYS=["broken"]):
            self.assertEqual(self.pay(gateway="broken").status_code, 502)
        self.assertEqual(Payment.objects.get().status, Payment.Status.FAILED)
        self.assertEqual(self.cancel(self.token).status_code, 200)

    def test_verify_error_leaves_payment_open(self):
        REGISTRY["broken"] = FailingGateway
        self.addCleanup(REGISTRY.pop, "broken")
        payment = Payment.objects.create(order=self.order, gateway="broken", amount=1)
        with override_settings(PAYMENT_GATEWAYS=["broken"]):
            r = self.client.get("/api/payments/callback/broken/", {"payment": payment.pk})
        self.assertEqual(parse_qs(urlparse(r["Location"]).query), {"status": ["failed"]})
        payment.refresh_from_db()
        self.assertEqual(payment.status, "initiated")
        self.assertEqual(Order.objects.get().status, "pending_payment")

    def test_dev_bank_page(self):
        self.pay()
        payment = Payment.objects.get()
        r = self.client.get("/api/payments/dev-bank/", {"payment": payment.pk, "callback": "http://x/cb"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(self.order.public_id, r.content.decode())

    def test_pay_requires_csrf(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        r = strict.post(self.pay_url, {"gateway": "dev"}, content_type="application/json")
        self.assertEqual(r.status_code, 403)


class ExpireOrdersTests(TestCase):
    def setUp(self):
        cache.clear()
        self.order, _, self.product = place_order(self.client, quantity=3, stock=5)

    def run_cmd(self):
        out = StringIO()
        call_command("expire_orders", "--minutes", "60", stdout=out)
        return out.getvalue()

    def age(self, minutes):
        Order.objects.update(created_at=timezone.now() - timedelta(minutes=minutes))

    def test_fresh_order_is_kept(self):
        self.run_cmd()
        self.assertEqual(Order.objects.get().status, "pending_payment")

    def test_old_unpaid_order_is_cancelled_and_stock_returned(self):
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.age(120)
        self.run_cmd()
        self.product.refresh_from_db()
        self.assertEqual((Order.objects.get().status, self.product.stock), ("cancelled", 5))

    def test_recent_payment_attempt_protects_order(self):
        self.age(120)
        Payment.objects.create(order=self.order, gateway="dev", amount=1)
        self.run_cmd()
        self.assertEqual(Order.objects.get().status, "pending_payment")

    def test_paid_order_is_never_touched(self):
        self.age(120)
        Order.objects.update(status="paid")
        self.run_cmd()
        self.assertEqual(Order.objects.get().status, "paid")
