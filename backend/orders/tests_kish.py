import hashlib
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from cryptography.hazmat.primitives import hashes, padding as sym_padding, serialization
from cryptography.hazmat.primitives.asymmetric import padding as rsa_padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import Payment
from .payments import GatewayError
from .payments.kish import authentication_envelope
from .tests_payment import place_order

PRIVATE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_PEM = PRIVATE.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
).decode()
TERMINAL, PASSWORD = "0A1B2C3D", "00112233"
SETTINGS = dict(
    PAYMENT_GATEWAYS=["kish"],
    KISH_TERMINAL_ID=TERMINAL,
    KISH_PASSWORD=PASSWORD,
    KISH_ACCEPTOR_ID="ACC1",
    KISH_PUBLIC_KEY=PUBLIC_PEM,
    PUBLIC_BASE_URL="https://shop.example",
)
POST = "orders.payments.kish.post_json"


class EnvelopeTests(TestCase):
    def test_bank_can_open_the_envelope(self):
        env = authentication_envelope(PUBLIC_PEM, TERMINAL, PASSWORD, 1000000)
        opened = PRIVATE.decrypt(bytes.fromhex(env["data"]), rsa_padding.PKCS1v15())
        key, digest = opened[:16], opened[16:]
        # The bank has the key but not our ciphertext here, so rebuild it to check the HMAC part and the plain text.
        self.assertEqual(len(digest), 32)
        iv = bytes.fromhex(env["iv"])
        padder = sym_padding.PKCS7(128).padder()
        plain = bytes.fromhex(f"{TERMINAL}{PASSWORD}{'1000000'.zfill(12)}00")
        enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
        ciphertext = enc.update(padder.update(plain) + padder.finalize()) + enc.finalize()
        self.assertEqual(hashlib.sha256(ciphertext).digest(), digest)

    def test_key_with_escaped_newlines_and_bare_base64_are_accepted(self):
        one_line = PUBLIC_PEM.strip().replace("\n", "\\n")
        authentication_envelope(one_line, TERMINAL, PASSWORD, 10)
        body = "".join(PUBLIC_PEM.strip().splitlines()[1:-1])
        authentication_envelope(body, TERMINAL, PASSWORD, 10)

    def test_bad_key_or_credentials_raise_gateway_error(self):
        with self.assertRaises(GatewayError):
            authentication_envelope("not a key", TERMINAL, PASSWORD, 10)
        with self.assertRaises(GatewayError):
            authentication_envelope(PUBLIC_PEM, "zz", PASSWORD, 10)


@override_settings(**SETTINGS)
class KishTests(TestCase):
    def setUp(self):
        cache.clear()
        self.order, self.token, _ = place_order(self.client)  # 100000 toman
        self.pay_url = f"/api/orders/{self.order.public_id}/pay/"

    def start(self):
        with patch(POST, return_value={"responseCode": "00", "result": {"token": "KTOK"}}) as m:
            r = self.client.post(self.pay_url, {"gateway": "kish", "access_token": self.token}, content_type="application/json")
        return r, m

    def callback(self, payment, answer=None, **over):
        params = {
            "payment": str(payment.pk),
            "responseCode": "0",
            "token": "KTOK",
            "retrievalReferenceNumber": "RRN1",
            "systemTraceAuditNumber": "STAN1",
        }
        params.update(over)
        with patch(POST, return_value=answer or {"responseCode": "00"}) as m:
            r = self.client.post(f"/api/payments/callback/kish/?payment={params.pop('payment')}", params)
        return r, m

    def status(self, r):
        return parse_qs(urlparse(r["Location"]).query)["status"]

    def test_start_sends_rial_amount_and_returns_form(self):
        r, m = self.start()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(
            r.json(), {"method": "POST", "url": "https://ikc.shaparak.ir/iuiv3/IPG/Index/", "fields": {"tokenIdentity": "KTOK"}}
        )
        payment = Payment.objects.get()
        sent = m.call_args.args[1]["request"]
        self.assertEqual(sent["amount"], 1000000)
        self.assertEqual(sent["paymentId"], str(payment.pk))
        self.assertEqual(sent["terminalId"], TERMINAL)
        self.assertEqual(sent["revertUri"], f"https://shop.example/api/payments/callback/kish/?payment={payment.pk}")
        self.assertEqual(payment.token, "KTOK")

    def test_token_failure_gives_502(self):
        with patch(POST, return_value={"responseCode": "909", "result": None}):
            r = self.client.post(self.pay_url, {"gateway": "kish", "access_token": self.token}, content_type="application/json")
        self.assertEqual(r.status_code, 502)

    def test_missing_settings_give_502(self):
        with override_settings(KISH_PUBLIC_KEY=""):
            r = self.client.post(self.pay_url, {"gateway": "kish", "access_token": self.token}, content_type="application/json")
        self.assertEqual(r.status_code, 502)

    def test_successful_payment(self):
        self.start()
        payment = Payment.objects.get()
        r, m = self.callback(payment)
        self.assertEqual(self.status(r), ["success"])
        self.assertEqual(m.call_args.args[1]["tokenIdentity"], "KTOK")
        self.order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual((self.order.status, payment.status, payment.reference), ("paid", "succeeded", "RRN1"))

    def test_user_cancel_never_confirms(self):
        self.start()
        payment = Payment.objects.get()
        r, m = self.callback(payment, responseCode="17")
        self.assertEqual(self.status(r), ["failed"])
        m.assert_not_called()
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "pending_payment")

    def test_confirmation_refused_fails(self):
        self.start()
        payment = Payment.objects.get()
        r, _ = self.callback(payment, {"responseCode": "94"})
        self.assertEqual(self.status(r), ["failed"])

    def test_token_from_another_session_is_rejected(self):
        self.start()
        payment = Payment.objects.get()
        r, m = self.callback(payment, token="OTHER")
        self.assertEqual(self.status(r), ["failed"])
        m.assert_not_called()

    def test_confirmation_network_error_leaves_payment_open(self):
        self.start()
        payment = Payment.objects.get()
        with patch(POST, side_effect=GatewayError("timeout")):
            r = self.client.post(
                f"/api/payments/callback/kish/?payment={payment.pk}",
                {"responseCode": "0", "token": "KTOK", "retrievalReferenceNumber": "R", "systemTraceAuditNumber": "S"},
            )
        self.assertEqual(self.status(r), ["failed"])
        payment.refresh_from_db()
        self.assertEqual(payment.status, "initiated")

    def test_unknown_payment_id_is_rejected(self):
        r = self.client.post("/api/payments/callback/kish/?payment=424242", {"responseCode": "0", "token": "KTOK"})
        self.assertEqual(self.status(r), ["failed"])

    def test_second_callback_does_nothing(self):
        self.start()
        payment = Payment.objects.get()
        self.callback(payment)
        _, m = self.callback(payment)
        m.assert_not_called()
