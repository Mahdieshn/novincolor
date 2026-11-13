"""SMS to the customer when an order changes state (paid, processing, shipped).

When an order is paid (= a new order is registered) the shop managers in `settings.SMS_ADMIN_PHONES` also get a
message with the total (`settings.SMS_ADMIN_TEXT`).

Plain-text messages through sms.ir's bulk API (POST /v1/send/bulk) from our service line; the texts live in
`settings.SMS_ORDER_TEXTS`. Sending never breaks the order flow: it runs after the database commit and any
failure is only logged. Without SMSIR_API_KEY and SMSIR_LINE_NUMBER nothing is sent. The paid text carries a
tracking link only when SITE_URL is set; without it the same text is sent without the link.
"""

import logging

from django.conf import settings
from django.db import transaction

from .payments.base import GatewayError
from .payments.http import post_json

log = logging.getLogger(__name__)

SEND_URL = "https://api.sms.ir/v1/send/bulk"
EVENTS = ("paid", "processing", "shipped")


class SmsError(Exception):
    pass


def enabled():
    return bool(settings.SMSIR_API_KEY and settings.SMSIR_LINE_NUMBER)


def send_text(phone, text):
    """Send one message. Raises SmsError if sms.ir did not accept it."""
    try:
        answer = post_json(
            SEND_URL,
            {"lineNumber": int(settings.SMSIR_LINE_NUMBER), "messageText": text, "mobiles": [phone], "sendDateTime": None},
            timeout=10,
            headers={"X-API-KEY": settings.SMSIR_API_KEY, "Accept": "application/json"},
        )
    except GatewayError as exc:
        raise SmsError(f"sms.ir is unreachable: {exc}") from exc
    ids = (answer.get("data") or {}).get("messageIds") or [None]
    if answer.get("status") != 1 or ids[0] in (None, 0):  # 0 = blacklisted number, None = invalid number or text
        raise SmsError(f"sms.ir refused the message: {answer}")


def render(order, event):
    texts = settings.SMS_ORDER_TEXTS
    key = "shipped_tracking" if event == "shipped" and order.tracking_code else event
    if key == "paid" and settings.SITE_URL:
        key = "paid_link"
    return texts[key].format(
        link=f"{settings.SITE_URL}/o/{order.public_id}",
        name=order.first_name.strip() or "دوست",
        order=order.public_id,  # never the internal sequential number
        tracking=order.tracking_code,
    )


def render_admin(order):
    return settings.SMS_ADMIN_TEXT.format(total=f"{order.total:,}")


def _deliver(order_pk, event):
    from .models import Order

    try:
        order = Order.objects.get(pk=order_pk)
        send_text(order.phone, render(order, event))
    except Exception:  # noqa: BLE001 - a failed SMS must never surface to the customer or the admin
        log.exception("Order SMS %s for order %s failed", event, order_pk)
    if event == "paid":
        for phone in settings.SMS_ADMIN_PHONES:
            try:
                send_text(phone, render_admin(order))
            except Exception:  # noqa: BLE001 - one failing number must not stop the others
                log.exception("Admin SMS for order %s to %s failed", order_pk, phone)


def _deliver_low_stock(product_name):
    text = settings.SMS_LOW_STOCK_TEXT.format(product=product_name)
    for phone in settings.SMS_ADMIN_PHONES:
        try:
            send_text(phone, text)
        except Exception:  # noqa: BLE001 - a failed SMS must never break checkout
            log.exception("Low-stock SMS for %r to %s failed", product_name, phone)


def notify_low_stock(product):
    """Tell the managers a product is nearly sold out (stock <= SMS_LOW_STOCK_THRESHOLD), after the commit."""
    if product.stock > settings.SMS_LOW_STOCK_THRESHOLD or not settings.SMS_ADMIN_PHONES or not enabled():
        return
    name = product.name
    transaction.on_commit(lambda: _deliver_low_stock(name))


def notify_order(order, event):
    """Queue the SMS for after the current transaction commits (no-op when SMS is not configured)."""
    if event not in EVENTS or not enabled():
        return
    transaction.on_commit(lambda: _deliver(order.pk, event))
