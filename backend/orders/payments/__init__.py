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
    codes = dict.fromkeys(code.strip() for code in settings.PAYMENT_GATEWAYS)
    return [code for code in codes if code in REGISTRY and (code != DevGateway.code or settings.DEBUG)]


def can_simulate_payment(user):
    return (
        not settings.DEBUG
        and user.is_authenticated
        and user.is_active
        and user.pk == settings.PAYMENT_DEV_USER_ID
        and any(code.strip() == DevGateway.code for code in settings.PAYMENT_GATEWAYS)
    )


def get_callback_gateway(code):
    """Let payments already at a bank settle after the bank is disabled for new payments."""
    gateway = REGISTRY.get(code)
    if gateway is None or (code == DevGateway.code and not settings.DEBUG):
        return None
    return gateway()
