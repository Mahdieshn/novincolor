from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from orders.payments.base import GatewayError

from .channels import OTPDeliveryError, SmsIrChannel

SETTINGS = dict(SMSIR_API_KEY="KEY", SMSIR_OTP_TEMPLATE_ID="123456", SMSIR_OTP_PARAMETER="CODE")
POST = "orders.payments.http.post_json"


@override_settings(**SETTINGS)
class SmsIrChannelTests(SimpleTestCase):
    def test_sends_template_with_code_and_api_key(self):
        with patch(POST, return_value={"status": 1, "message": "ok", "data": {"messageId": 1}}) as m:
            SmsIrChannel().send("09121234567", "482913")
        url, body = m.call_args.args
        self.assertEqual(url, "https://api.sms.ir/v1/send/verify")
        self.assertEqual(
            body,
            {"mobile": "09121234567", "templateId": 123456, "parameters": [{"name": "CODE", "value": "482913"}]},
        )
        self.assertEqual(m.call_args.kwargs["headers"]["x-api-key"], "KEY")

    def test_refusal_raises_delivery_error(self):
        with patch(POST, return_value={"status": 104, "message": "bad template"}):
            with self.assertRaises(OTPDeliveryError):
                SmsIrChannel().send("09121234567", "482913")

    def test_network_error_raises_delivery_error(self):
        with patch(POST, side_effect=GatewayError("timeout")):
            with self.assertRaises(OTPDeliveryError):
                SmsIrChannel().send("09121234567", "482913")

    def test_missing_settings_raise_delivery_error(self):
        with override_settings(SMSIR_API_KEY=""):
            with self.assertRaises(OTPDeliveryError):
                SmsIrChannel().send("09121234567", "482913")
