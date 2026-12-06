"""Starting and settling payments. Views stay thin; the rules live here."""

import logging

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Order, Payment, PaymentGatewayRotation
from .notifications import notify_order
from .payments import GatewayError, REGISTRY, enabled_codes

log = logging.getLogger(__name__)


class NotPayable(Exception):
    pass


class InvalidGateway(Exception):
    pass


class NoActiveGateways(Exception):
    pass


def callback_url(gateway_code):
    return settings.PUBLIC_BASE_URL + reverse("payment-callback", args=[gateway_code])


def _assign_gateway(order, codes):
    if order.automatic_payment_gateway in codes:
        return order.automatic_payment_gateway

    code = codes[0]
    if len(codes) > 1:
        rotation, _ = PaymentGatewayRotation.objects.select_for_update().get_or_create(pk=1)
        if rotation.last_gateway in codes:
            code = codes[(codes.index(rotation.last_gateway) + 1) % len(codes)]
        rotation.last_gateway = code
        rotation.save(update_fields=["last_gateway"])

    order.automatic_payment_gateway = code
    order.save(update_fields=["automatic_payment_gateway"])
    return code


def start_payment(order, gateway_code=None):
    """Create a Payment and ask the selected or automatically assigned gateway for a session."""
    codes = enabled_codes()
    if gateway_code is not None and gateway_code not in codes:
        raise InvalidGateway
    if not codes:
        raise NoActiveGateways

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != Order.Status.PENDING_PAYMENT:
            raise NotPayable
        gateway_code = gateway_code or _assign_gateway(order, codes)
        payment = Payment.objects.create(order=order, gateway=gateway_code, amount=order.total)
    try:
        start = REGISTRY[gateway_code]().start(payment, callback_url(gateway_code))
    except GatewayError:
        # The browser never received a bank session for this attempt.
        Payment.objects.filter(pk=payment.pk, status=Payment.Status.INITIATED).update(status=Payment.Status.FAILED)
        log.exception("Gateway %s failed to start payment for %s", gateway_code, order.number)
        raise
    if start.token:
        Payment.objects.filter(pk=payment.pk).update(token=start.token)
    return start


def settle_payment(payment_id, gateway, params):
    """Handle the bank's return trip. Idempotent: a repeated callback changes nothing.

    Returns the Payment, or None if the id is unknown. The browser is told "success" or
    "failed" only as a hint; the order status is the truth.
    """
    with transaction.atomic():
        payments = Payment.objects.filter(pk=payment_id, gateway=gateway.code)
        order_id = payments.values_list("order_id", flat=True).first()
        if order_id is None:
            return None
        # Serialize verification with cancellation, even for an older bank session.
        order = Order.objects.select_for_update().get(pk=order_id)
        payment = payments.select_for_update().get()
        if payment.status != Payment.Status.INITIATED:
            return payment
        result = gateway.verify(payment, params)  # GatewayError: stays "initiated", the caller handles it
        payment.raw = result.raw
        payment.verified_at = timezone.now()
        if not result.ok:
            payment.status = Payment.Status.FAILED
            payment.save()
            return payment
        payment.status = Payment.Status.SUCCEEDED
        payment.reference = result.reference
        payment.save()
        if order.status == Order.Status.PENDING_PAYMENT:
            order.status = Order.Status.PAID
            order.paid_at = payment.verified_at
            order.payment_gateway = payment.gateway
            order.payment_reference = payment.reference
            order.save()
            notify_order(order, "paid")
        else:
            # Money arrived for an order that is not waiting for it (cancelled meanwhile, or paid twice).
            payment.needs_refund = True
            payment.save(update_fields=["needs_refund"])
            log.error(
                "Payment %s succeeded but order %s is %s: needs a manual refund", payment.pk, order.number, order.status
            )
        return payment
