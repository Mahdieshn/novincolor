"""Payment gateways. Each gateway is one small class in this package.

To add a real bank: subclass `Gateway` in a new module, register it in `REGISTRY`,
and add its code to the PAYMENT_GATEWAYS environment variable. Nothing else changes.
"""

from django.conf import settings

from .base import Gateway, GatewayError, PayStart, VerifyResult  # noqa: F401
from .dev import DevGateway
from .kish import KishGateway
from .saderat import SaderatGateway

REGISTRY = {DevGateway.code: DevGateway, SaderatGateway.code: SaderatGateway, KishGateway.code: KishGateway}


def enabled_codes():
    codes = [c for c in settings.PAYMENT_GATEWAYS if c in REGISTRY]
    return [c for c in codes if not (c == DevGateway.code and not settings.DEBUG)]


def get_gateway(code):
    """Returns a gateway instance, or None if the code is unknown or not enabled."""
    return REGISTRY[code]() if code in enabled_codes() else None
