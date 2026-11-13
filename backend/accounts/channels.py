"""Delivery channels for one-time codes.

A channel is a class with a ``send(phone, code)`` method. Channels are enabled in
``settings.OTP_CHANNELS`` ({name: dotted path}), so adding Telegram or Bale later
means writing one class and registering it; nothing else changes.
"""
import logging

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)


class OTPDeliveryError(Exception):
    """The channel could not deliver the code."""


class OTPChannel:
    name = ""

    def send(self, phone: str, code: str) -> None:
        raise NotImplementedError


class ConsoleChannel(OTPChannel):
    """Development only: prints the code in the server console."""

    name = "console"

    def send(self, phone, code):
        if not settings.DEBUG:
            raise ImproperlyConfigured("The console OTP channel is only allowed when DEBUG=True.")
        logger.warning("OTP for %s: %s", phone, code)


class SmsIrChannel(OTPChannel):
    """sms.ir "verify" (template) SMS. The template text lives in the sms.ir panel and holds one parameter
    (default name CODE) that we fill with the code. Official docs: POST https://api.sms.ir/v1/send/verify.
    """

    name = "sms"
    url = "https://api.sms.ir/v1/send/verify"

    def send(self, phone, code):
        from orders.payments.base import GatewayError
        from orders.payments.http import post_json

        if not (settings.SMSIR_API_KEY and settings.SMSIR_OTP_TEMPLATE_ID):
            raise OTPDeliveryError("SMSIR_API_KEY / SMSIR_OTP_TEMPLATE_ID are not configured.")
        try:
            answer = post_json(
                self.url,
                {
                    "mobile": phone,
                    "templateId": int(settings.SMSIR_OTP_TEMPLATE_ID),
                    "parameters": [{"name": settings.SMSIR_OTP_PARAMETER, "value": code}],
                },
                timeout=10,
                headers={"x-api-key": settings.SMSIR_API_KEY, "Accept": "application/json"},
            )
        except GatewayError as exc:
            logger.error("sms.ir request failed: %s", exc)
            raise OTPDeliveryError("sms.ir is unreachable.") from exc
        if answer.get("status") != 1:
            logger.error("sms.ir refused the OTP: %s", answer)
            raise OTPDeliveryError("sms.ir refused the message.")


def available_channels() -> list[str]:
    return list(settings.OTP_CHANNELS)


def get_channel(name: str | None = None) -> OTPChannel:
    name = name or settings.OTP_DEFAULT_CHANNEL
    try:
        path = settings.OTP_CHANNELS[name]
    except KeyError:
        raise ValueError(f"Unknown OTP channel: {name}")
    return import_string(path)()
