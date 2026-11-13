"""Starting and settling payments. Views stay thin; the rules live here."""

import logging

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Order, Payment
from .notifications import notify_order

log = logging.getLogger(__name__)


class NotPayable(Exception):
    pass


def callback_url(gateway_code):
    return settings.PUBLIC_BASE_URL + reverse("payment-callback", args=[gateway_code])


def start_payment(order, gateway):
    """Create a Payment and ask the gateway for a session. Raises NotPayable or GatewayError."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != Order.Status.PENDING_PAYMENT:
            raise NotPayable
        payment = Payment.objects.create(order=order, gateway=gateway.code, amount=order.total)
    start = gateway.start(payment, callback_url(gateway.code))  # GatewayError: payment stays "initiated"
    if start.token:
        Payment.objects.filter(pk=payment.pk).update(token=start.token)
    return start


def settle_payment(payment_id, gateway, params):
    """Handle the bank's return trip. Idempotent: a repeated callback changes nothing.

    Returns the Payment, or None if the id is unknown. The browser is told "success" or
    "failed" only as a hint; the order status is the truth.
    """
    with transaction.atomic():
        payment = Payment.objects.select_for_update().filter(pk=payment_id, gateway=gateway.code).first()
        if payment is None:
            return None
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
        order = Order.objects.select_for_update().get(pk=payment.order_id)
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
