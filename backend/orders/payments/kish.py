"""IranKish (Kish) IPG v3, ported from the irankish-woocommerce plugin that runs on the live shop.

1. start:   POST tokenization/make (JSON). The amount (rial) is hidden inside "authenticationEnvelope":
            AES-128-CBC(terminalId + password + amount padded to 12 digits + "00", as hex bytes), the random AES
            key plus an HMAC-SHA256 of the ciphertext are RSA-encrypted (PKCS#1 v1.5) with the bank's public key.
            -> {"responseCode": "00", "result": {"token": "..."}}
2. browser: POST form to /iuiv3/IPG/Index/ with tokenIdentity.
3. bank:    POSTs the browser to revertUri with responseCode, token, retrievalReferenceNumber, systemTraceAuditNumber.
            The bank does not send our payment id back, so we put it in the revertUri query string.
4. verify:  if responseCode is 0, POST confirmation/purchase (JSON) -> {"responseCode": "00"}.

The amount cannot be tampered with: it is sealed in the envelope and the token belongs to it. We also check that
the token in the callback is the one we stored. TLS certificates are verified.
"""

import binascii
import hashlib
import os
import time
import uuid
from urllib.parse import urlencode

from django.conf import settings

from core.money import toman_to_rial

from .base import Gateway, GatewayError, PayStart, VerifyResult
from .http import post_json

BASE = "https://ikc.shaparak.ir"
TOKEN_URL = f"{BASE}/api/v3/tokenization/make"
PAY_URL = f"{BASE}/iuiv3/IPG/Index/"
CONFIRM_URL = f"{BASE}/api/v3/confirmation/purchase"
CANCELLED_BY_USER = "17"


def _load_public_key(text):
    from cryptography.hazmat.primitives import serialization

    text = text.strip().replace("\\n", "\n")  # .env files hold the key on one line with literal \n
    if "BEGIN" not in text:  # the bank may hand out the bare base64 body
        text = f"-----BEGIN PUBLIC KEY-----\n{text}\n-----END PUBLIC KEY-----"
    try:
        return serialization.load_pem_public_key(text.encode())
    except ValueError as exc:
        raise GatewayError(f"KISH_PUBLIC_KEY is not a valid public key: {exc}") from exc


def authentication_envelope(public_key_text, terminal_id, password, amount_rial):
    from cryptography.hazmat.primitives import padding as sym_padding
    from cryptography.hazmat.primitives.asymmetric import padding as rsa_padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    try:
        plain = binascii.unhexlify(f"{terminal_id}{password}{str(amount_rial).zfill(12)}00")
    except (binascii.Error, ValueError) as exc:
        raise GatewayError("Kish terminal id and password must be hexadecimal digits.") from exc
    key, iv = os.urandom(16), os.urandom(16)
    padder = sym_padding.PKCS7(128).padder()
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    ciphertext = encryptor.update(padder.update(plain) + padder.finalize()) + encryptor.finalize()
    digest = hashlib.sha256(ciphertext).digest()
    sealed = _load_public_key(public_key_text).encrypt(key + digest, rsa_padding.PKCS1v15())
    return {"data": sealed.hex(), "iv": iv.hex()}


class KishGateway(Gateway):
    code = "kish"
    label = "ایران‌کیش"

    def _setting(self, name):
        value = getattr(settings, name)
        if not value:
            raise GatewayError(f"{name} is not configured.")
        return value

    def start(self, payment, callback_url):
        terminal = self._setting("KISH_TERMINAL_ID")
        amount = toman_to_rial(payment.amount)
        envelope = authentication_envelope(
            self._setting("KISH_PUBLIC_KEY"), terminal, self._setting("KISH_PASSWORD"), amount
        )
        data = post_json(
            TOKEN_URL,
            {
                "request": {
                    "acceptorId": self._setting("KISH_ACCEPTOR_ID"),
                    "amount": amount,
                    "billInfo": None,
                    "requestId": uuid.uuid4().hex[:16],
                    "paymentId": str(payment.pk),
                    "requestTimestamp": int(time.time()),
                    "revertUri": f"{callback_url}?{urlencode({'payment': payment.pk})}",
                    "terminalId": terminal,
                    "transactionType": "Purchase",
                },
                "authenticationEnvelope": envelope,
            },
        )
        token = (data.get("result") or {}).get("token")
        if str(data.get("responseCode")) not in ("00", "0") or not token:
            raise GatewayError(f"Kish did not issue a token: {data.get('responseCode')} {data.get('description')}")
        return PayStart(method="POST", url=PAY_URL, fields={"tokenIdentity": token}, token=token)

    def payment_id(self, params):
        try:
            return int(params.get("payment"))
        except (TypeError, ValueError):
            return None

    def verify(self, payment, params):
        raw = {k: v for k, v in params.items() if k != "payment"}
        reference = str(params.get("retrievalReferenceNumber") or "")
        code = str(params.get("responseCode"))
        if code not in ("0", "00"):
            return VerifyResult(ok=False, reference=reference, raw={**raw, "cancelled": code == CANCELLED_BY_USER})
        if not payment.token or params.get("token") != payment.token:
            return VerifyResult(ok=False, raw={**raw, "mismatch": True})
        answer = post_json(
            CONFIRM_URL,
            {
                "terminalId": self._setting("KISH_TERMINAL_ID"),
                "retrievalReferenceNumber": params.get("retrievalReferenceNumber", ""),
                "systemTraceAuditNumber": params.get("systemTraceAuditNumber", ""),
                "tokenIdentity": payment.token,
            },
        )
        raw["confirmation"] = answer
        ok = str(answer.get("responseCode")) in ("0", "00")
        return VerifyResult(ok=ok, reference=reference, raw=raw)
