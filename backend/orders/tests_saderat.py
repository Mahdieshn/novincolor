from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.core.cache import cache
from django.test import TestCase, override_settings

from catalog.models import Product

from .models import Order, Payment
from .payments import GatewayError
from .payments.http import post_form
from .tests_payment import place_order

TERMINAL = "12345678"
SETTINGS = dict(PAYMENT_GATEWAYS=["saderat"], SADERAT_TERMINAL_ID=TERMINAL, PUBLIC_BASE_URL="https://shop.example")


def bank_callback(payment, **over):
    data = {
        "respcode": "0",
        "respmsg": "موفق",
        "amount": str(payment.amount * 10),
        "invoiceid": str(payment.pk),
        "terminalid": TERMINAL,
        "tracenumber": "555",
        "rrn": "999888",
        "datepaid": "2026-11-14",
        "digitalreceipt": "RECEIPT-1",
        "issuerbank": "x",
        "cardnumber": "603799******1234",
    }
    data.update(over)
    return data


@override_settings(**SETTINGS)
class SaderatTests(TestCase):
    def setUp(self):
        cache.clear()
        self.order, self.token, _ = place_order(self.client)  # total 100000 toman = 1,000,000 rial
        self.pay_url = f"/api/orders/{self.order.public_id}/pay/"

    def pay(self):
        return self.client.post(
            self.pay_url, {"gateway": "saderat", "access_token": self.token}, content_type="application/json"
        )

    def start(self):
        with patch("orders.payments.saderat.post_form", return_value={"Status": 0, "Accesstoken": "TOK123"}) as m:
            r = self.pay()
        return r, m

    def callback(self, payment, advice, **over):
        with patch("orders.payments.saderat.post_form", return_value=advice) as m:
            r = self.client.post("/api/payments/callback/saderat/", bank_callback(payment, **over))
        return r, m

    def test_start_asks_for_token_in_rial_and_returns_post_form(self):
        r, m = self.start()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(
            r.json(),
            {
                "method": "POST",
                "url": "https://sepehr.shaparak.ir:8080",
                "fields": {"TerminalID": TERMINAL, "getMethod": "1", "token": "TOK123"},
            },
        )
        payment = Payment.objects.get()
        sent = m.call_args.args[1]
        self.assertEqual(sent["Amount"], 1000000)
        self.assertEqual(sent["InvoiceID"], payment.pk)
        self.assertEqual(sent["TerminalID"], TERMINAL)
        self.assertEqual(sent["callbackURL"], "https://shop.example/api/payments/callback/saderat/")
        self.assertEqual(payment.token, "TOK123")

    def test_host_is_configurable(self):
        with override_settings(SADERAT_HOST="mabna.shaparak.ir"):
            r, m = self.start()
        self.assertEqual(m.call_args.args[0], "https://mabna.shaparak.ir:8081/V1/PeymentApi/GetToken")
        self.assertEqual(r.json()["url"], "https://mabna.shaparak.ir:8080")

    def test_token_failure_gives_502(self):
        with patch("orders.payments.saderat.post_form", return_value={"Status": 5, "Accesstoken": ""}):
            self.assertEqual(self.pay().status_code, 502)

    def test_missing_terminal_gives_502(self):
        with override_settings(SADERAT_TERMINAL_ID=""):
            self.assertEqual(self.pay().status_code, 502)

    def test_successful_payment(self):
        self.start()
        payment = Payment.objects.get()
        r, m = self.callback(payment, {"Status": "Ok", "ReturnId": "1000000", "Message": ""})
        self.assertEqual(parse_qs(urlparse(r["Location"]).query)["status"], ["success"])
        self.assertEqual(m.call_args.args[1], {"digitalreceipt": "RECEIPT-1", "Tid": TERMINAL})
        self.order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual((self.order.status, payment.status, payment.reference), ("paid", "succeeded", "999888"))
        self.assertNotIn("cardnumber", payment.raw)

    def test_bank_declined_never_calls_advice(self):
        self.start()
        payment = Payment.objects.get()
        r, m = self.callback(payment, {}, respcode="-1")
        self.assertEqual(parse_qs(urlparse(r["Location"]).query)["status"], ["failed"])
        m.assert_not_called()
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "pending_payment")

    def test_advice_amount_must_match_our_amount(self):
        self.start()
        payment = Payment.objects.get()
        # The browser posts a low "amount", the bank's advice says 1000 rial: not our 1,000,000.
        r, _ = self.callback(payment, {"Status": "Ok", "ReturnId": "1000"}, amount="1000")
        self.assertEqual(parse_qs(urlparse(r["Location"]).query)["status"], ["failed"])
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "pending_payment")

    def test_advice_not_ok_fails(self):
        self.start()
        payment = Payment.objects.get()
        r, _ = self.callback(payment, {"Status": "Error", "ReturnId": "1000000"})
        self.assertEqual(parse_qs(urlparse(r["Location"]).query)["status"], ["failed"])

    def test_wrong_terminal_is_rejected_without_advice(self):
        self.start()
        payment = Payment.objects.get()
        r, m = self.callback(payment, {"Status": "Ok", "ReturnId": "1000000"}, terminalid="99999999")
        self.assertEqual(parse_qs(urlparse(r["Location"]).query)["status"], ["failed"])
        m.assert_not_called()

    def test_advice_network_error_leaves_payment_open(self):
        self.start()
        payment = Payment.objects.get()
        with patch("orders.payments.saderat.post_form", side_effect=GatewayError("timeout")):
            r = self.client.post("/api/payments/callback/saderat/", bank_callback(payment))
        self.assertEqual(parse_qs(urlparse(r["Location"]).query), {"status": ["failed"]})
        payment.refresh_from_db()
        self.assertEqual(payment.status, "initiated")

    def test_callback_cannot_be_replayed_for_another_order(self):
        self.start()
        payment = Payment.objects.get()
        other = Order.objects.get()  # same order; forge an unknown invoice instead
        r, m = self.callback(payment, {"Status": "Ok", "ReturnId": "1000000"}, invoiceid="424242")
        self.assertEqual(parse_qs(urlparse(r["Location"]).query), {"status": ["failed"]})
        m.assert_not_called()
        self.assertEqual(other.status, "pending_payment")

    def test_second_callback_does_nothing(self):
        self.start()
        payment = Payment.objects.get()
        self.callback(payment, {"Status": "Ok", "ReturnId": "1000000"})
        _, m = self.callback(payment, {"Status": "Ok", "ReturnId": "1000000"})
        m.assert_not_called()


class PostFormTests(TestCase):
    def test_network_error_becomes_gateway_error(self):
        with patch("urllib.request.urlopen", side_effect=OSError("boom")):
            with self.assertRaises(GatewayError):
                post_form("https://example.invalid", {"a": 1})

    def test_bad_json_becomes_gateway_error(self):
        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b"<html>"

        with patch("urllib.request.urlopen", return_value=Resp()):
            with self.assertRaises(GatewayError):
                post_form("https://example.invalid", {"a": 1})
