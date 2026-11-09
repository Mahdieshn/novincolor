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


def available_channels() -> list[str]:
    return list(settings.OTP_CHANNELS)


def get_channel(name: str | None = None) -> OTPChannel:
    name = name or settings.OTP_DEFAULT_CHANNEL
    try:
        path = settings.OTP_CHANNELS[name]
    except KeyError:
        raise ValueError(f"Unknown OTP channel: {name}")
    return import_string(path)()
