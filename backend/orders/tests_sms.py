from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings

from accounts.models import User

from .checkout import advance_order
from .notifications import SmsError, send_text
from .payments.base import GatewayError
from .tests_checkout import make_order
from .tests_payment import place_order

SETTINGS = dict(
    SMSIR_API_KEY="KEY", SMSIR_LINE_NUMBER="30002000", SITE_URL="https://shop.test", DEBUG=True, PAYMENT_GATEWAYS=["dev"]
)
POST = "orders.notifications.post_json"
OK = {"status": 1, "message": "موفق", "data": {"packId": "x", "messageIds": [111], "cost": 1.0}}


@override_settings(**SETTINGS)
class OrderSmsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.customer = User.objects.create_user("09123456789", phone_verified=True)

    def advance(self, order, target):
        with patch(POST, return_value=OK) as m, self.captureOnCommitCallbacks(execute=True):
            advance_order(order, target)
        return m

    def test_shipped_message(self):
        order = make_order(self.customer, status="processing")
        m = self.advance(order, "shipped")
        url, body = m.call_args.args
        self.assertEqual(url, "https://api.sms.ir/v1/send/bulk")
        self.assertEqual(body["mobiles"], ["09123456789"])
        self.assertEqual(body["lineNumber"], 30002000)
        self.assertIn(order.public_id, body["messageText"])
        self.assertIn("ارسال", body["messageText"])
        self.assertEqual(m.call_args.kwargs["headers"]["X-API-KEY"], "KEY")

    def test_processing_message(self):
        order = make_order(self.customer, status="paid")
        m = self.advance(order, "processing")
        self.assertIn(order.public_id, m.call_args.args[1]["messageText"])
        self.assertIn("آماده", m.call_args.args[1]["messageText"])

    def test_shipped_message_includes_tracking_code_when_present(self):
        order = make_order(self.customer, status="processing")
        order.tracking_code = "2400111222333"
        order.save()
        m = self.advance(order, "shipped")
        self.assertIn("2400111222333", m.call_args.args[1]["messageText"])

    def test_shipped_message_without_tracking_code(self):
        order = make_order(self.customer, status="processing")
        m = self.advance(order, "shipped")
        self.assertNotIn("رهگیری", m.call_args.args[1]["messageText"])

    def test_paid_message_after_successful_payment(self):
        order, token, _ = place_order(self.client)
        with patch(POST, return_value=OK) as m, self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(
                f"/api/orders/{order.public_id}/pay/", {"gateway": "dev", "access_token": token}, content_type="application/json"
            )
            self.assertEqual(r.status_code, 200, r.content)
            payment = order.payments.get()
            self.client.get("/api/payments/callback/dev/", {"payment": payment.pk, "result": "ok"})
        order.refresh_from_db()
        self.assertEqual(order.status, "paid")
        self.assertIn(order.public_id, m.call_args.args[1]["messageText"])
        self.assertNotIn("100,000", m.call_args.args[1]["messageText"])  # no price in the SMS

    def pay(self):
        order, token, _ = place_order(self.client)
        with patch(POST, return_value=OK) as m, self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                f"/api/orders/{order.public_id}/pay/", {"gateway": "dev", "access_token": token}, content_type="application/json"
            )
            payment = order.payments.get()
            self.client.get("/api/payments/callback/dev/", {"payment": payment.pk, "result": "ok"})
        order.refresh_from_db()
        return order, m

    def test_manager_gets_new_order_sms_with_total_when_paid(self):
        with override_settings(SMS_ADMIN_PHONES=["09120000000"]):
            order, m = self.pay()
        texts = {c.args[1]["mobiles"][0]: c.args[1]["messageText"] for c in m.call_args_list}
        self.assertEqual(order.status, "paid")
        self.assertEqual(len(texts), 2)
        self.assertIn(f"{order.total:,}", texts["09120000000"])
        self.assertNotIn(order.public_id, texts["09120000000"])

    def test_manager_gets_nothing_on_other_events_or_when_unset(self):
        order = make_order(self.customer, status="processing")
        with override_settings(SMS_ADMIN_PHONES=["09120000000"]):
            m = self.advance(order, "shipped")
        self.assertEqual([c.args[1]["mobiles"] for c in m.call_args_list], [["09123456789"]])
        _, m = self.pay()
        self.assertEqual(m.call_count, 1)  # customer only: SMS_ADMIN_PHONES is empty

    def place(self, stock, quantity=1):
        with patch(POST, return_value=OK) as m, self.captureOnCommitCallbacks(execute=True):
            _, _, product = place_order(self.client, quantity=quantity, stock=stock)
        return product, m

    def test_manager_gets_low_stock_sms(self):
        with override_settings(SMS_ADMIN_PHONES=["09120000000"]):
            product, m = self.place(stock=4, quantity=2)  # 4 -> 2
        self.assertEqual(m.call_count, 1)
        self.assertEqual(m.call_args.args[1]["mobiles"], ["09120000000"])
        self.assertEqual(m.call_args.args[1]["messageText"], f"موجودی {product.name} رو به اتمام است.")

    def test_no_low_stock_sms_while_stock_is_above_threshold(self):
        with override_settings(SMS_ADMIN_PHONES=["09120000000"]):
            _, m = self.place(stock=10)  # 10 -> 9
        m.assert_not_called()

    def test_no_low_stock_sms_when_no_manager_is_configured(self):
        _, m = self.place(stock=2)
        m.assert_not_called()

    def test_paid_message_has_the_short_link_only_when_site_url_is_set(self):
        from .notifications import render

        order = make_order(self.customer, status="paid")
        self.assertIn(f"https://shop.test/o/{order.public_id}", render(order, "paid"))
        with override_settings(SITE_URL=""):
            text = render(order, "paid")
        self.assertNotIn("/o/", text)
        self.assertNotIn("پیگیری", text)
        self.assertIn(order.public_id, text)

    def test_nothing_is_sent_when_not_configured(self):
        for missing in ("SMSIR_API_KEY", "SMSIR_LINE_NUMBER"):
            with self.subTest(missing=missing):
                order = make_order(self.customer, status="processing")
                with override_settings(**{missing: ""}):
                    m = self.advance(order, "shipped")
                m.assert_not_called()

    def test_sms_failure_never_breaks_the_status_change(self):
        order = make_order(self.customer, status="processing")
        with patch(POST, side_effect=GatewayError("down")), self.assertLogs("orders.notifications", level="ERROR"):
            with self.captureOnCommitCallbacks(execute=True):
                advance_order(order, "shipped")
        order.refresh_from_db()
        self.assertEqual(order.status, "shipped")


@override_settings(**SETTINGS)
class SendTextTests(TestCase):
    def test_blacklisted_number_is_an_error(self):
        with patch(POST, return_value={"status": 1, "data": {"messageIds": [0]}}):
            with self.assertRaises(SmsError):
                send_text("09123456789", "x")

    def test_invalid_number_is_an_error(self):
        with patch(POST, return_value={"status": 1, "data": {"messageIds": [None]}}):
            with self.assertRaises(SmsError):
                send_text("09123456789", "x")

    def test_error_status_is_an_error(self):
        with patch(POST, return_value={"status": 101, "message": "bad line"}):
            with self.assertRaises(SmsError):
                send_text("09123456789", "x")
