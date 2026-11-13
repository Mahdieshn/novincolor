from datetime import timedelta
from io import StringIO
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
