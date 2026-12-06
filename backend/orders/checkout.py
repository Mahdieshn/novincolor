"""Turning a validated cart into an Order.

Stock is reserved (decremented) when the order is created, under row locks, so two
shoppers can never buy the last unit. `cancel_order` gives it back. Unpaid orders
holding stock forever is a known gap: expiring them is planned with payments.
"""

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from accounts.models import User
from catalog.models import Product

from .cart import check_cart
from .models import Order, OrderItem, Payment
from .notifications import notify_low_stock, notify_order


class CartProblems(Exception):
    """Raised when some line can't be ordered. `lines` are the failing CartLine objects."""

    def __init__(self, lines):
        self.lines = lines


class PaymentInProgress(ValueError):
    pass


def shipping_cost_for(subtotal, shipping):
    """Placeholder: shipping is free until the real rules exist."""
    return 0


def user_for_guest(phone):
    user, _ = User.objects.get_or_create(phone=phone)  # phone_verified stays False
    return user


@transaction.atomic
def create_order(*, items, user, customer, shipping, recipient=None, note=""):
    """Returns (order, access_token). Raises CartProblems if the cart is not orderable right now."""
    ids = [item["product"] for item in items]
    # Lock the rows first so the stock we check is the stock we decrement.
    list(Product.objects.select_for_update().filter(id__in=ids).order_by("id"))

    result = check_cart(items)
    failing = [line for line in result.lines if line.problems]
    if failing:
        raise CartProblems(failing)

    subtotal = sum(line.line_total for line in result.lines)
    shipping_cost = shipping_cost_for(subtotal, shipping)
    order = Order.objects.create(
        user=user,
        first_name=customer["first_name"],
        last_name=customer["last_name"],
        phone=customer["phone"],
        province=shipping["province"].name,
        city=shipping["city"].name,
        province_ref=shipping["province"],
        city_ref=shipping["city"],
        address=shipping["address"],
        postal_code=shipping["postal_code"],
        recipient_first_name=recipient["first_name"] if recipient else "",
        recipient_last_name=recipient["last_name"] if recipient else "",
        recipient_phone=recipient["phone"] if recipient else "",
        note=note,
        subtotal=subtotal,
        shipping_cost=shipping_cost,
        total=subtotal + shipping_cost,
    )
    for line in result.lines:
        product = line.product
        first_image = next(iter(product.images.all()), None)
        OrderItem.objects.create(
            order=order,
            product=product,
            name=product.name,
            slug=product.slug,
            image=first_image.image.name if first_image else "",
            unit_price=line.unit_price,
            quantity=line.quantity,
        )
        Product.objects.filter(pk=product.pk).update(stock=F("stock") - line.quantity)
        product.refresh_from_db(fields=["stock"])
        notify_low_stock(product)  # no-op unless the stock is now nearly gone
    return order, order.issue_access_token()


@transaction.atomic
def cancel_order(order, *, by_customer=False):
    """Cancel an unpaid order and return its stock. Paid orders need a human (refund)."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if by_customer and order.status == Order.Status.CANCELLED:
        return order
    if order.status != Order.Status.PENDING_PAYMENT:
        raise ValueError("Only orders waiting for payment can be cancelled automatically.")
    # Payment creation takes the same order lock before opening a bank session.
    if by_customer and order.payments.filter(status=Payment.Status.INITIATED).exists():
        raise PaymentInProgress
    for item in order.items.exclude(product=None):
        Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status", "updated_at"])
    return order


# status -> the only statuses an admin may move it to (cancelling unpaid orders has its own function)
NEXT_STATUS = {
    Order.Status.PAID: {Order.Status.PROCESSING, Order.Status.SHIPPED},
    Order.Status.PROCESSING: {Order.Status.SHIPPED},
}


@transaction.atomic
def advance_order(order, target):
    """Move a paid order forward (paid -> processing -> shipped). Raises ValueError otherwise."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if target not in NEXT_STATUS.get(order.status, set()):
        raise ValueError(f"{order.status} -> {target} is not allowed")
    order.status = target
    fields = ["status", "updated_at"]
    if target == Order.Status.SHIPPED:
        order.shipped_at = timezone.now()
        fields.append("shipped_at")
    order.save(update_fields=fields)
    notify_order(order, target)  # no-op for statuses without a message
    return order
