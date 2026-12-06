from datetime import timedelta

from django.db.models import Q
from django.http import Http404
from django.views.decorators.cache import never_cache
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.exceptions import Throttled
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from accounts.views import client_ip

from .cart import check_cart
from .checkout import CartProblems, PaymentInProgress, cancel_order, create_order, user_for_guest
from .models import Order
from .serializers import (
    CartOutSerializer,
    CartValidateInSerializer,
    CheckoutInSerializer,
    CheckoutOutSerializer,
    ActiveOrderSerializer,
    OrderAccessSerializer,
    OrderDetailSerializer,
    OrderListItemSerializer,
    OrderSummarySerializer,
    OrderTrackingQuerySerializer,
    OrderTrackingSerializer,
    serialize_cart,
)

MAX_ORDERS_PER_PHONE_PER_HOUR = 10


@extend_schema(
    tags=["cart"],
    summary="Check a cart against real prices and stock",
    description=(
        "Stateless: nothing is stored. Always 200 for a well-formed body; problems are reported per line. "
        "The server never changes quantities itself."
    ),
    request=CartValidateInSerializer,
    responses={200: CartOutSerializer, 400: OpenApiResponse(description="Malformed body")},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def cart_validate(request):
    serializer = CartValidateInSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = check_cart(serializer.validated_data["items"])
    return Response(serialize_cart(result))


class CheckoutThrottle(SimpleRateThrottle):
    scope = "checkout"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": client_ip(request)}


@extend_schema(
    tags=["orders"],
    summary="Create an order from a cart",
    description=(
        "Prices come from the server; any `price` sent is only used to detect a stale cart. "
        "Stock is reserved immediately. Signed in: the order belongs to the session user and "
        "`customer.phone` is ignored. Guest: `customer.phone` is required and the order is attached to an "
        "unverified account for that number (this gives the guest no access to order history). "
        "The returned `access_token` is shown once and lets the same browser read this order for 24 hours."
    ),
    request=CheckoutInSerializer,
    responses={
        201: CheckoutOutSerializer,
        400: OpenApiResponse(
            description=(
                "Field errors, or cart problems as "
                '`{"items": [{"product": 1, "code": "out_of_stock", "message": "..."}]}`'
            )
        ),
        429: OpenApiResponse(description="Too many orders"),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([CheckoutThrottle])
def checkout(request):
    serializer = CheckoutInSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    customer = dict(data["customer"])

    if request.user.is_authenticated:
        user = request.user
        customer["phone"] = user.phone
    else:
        if not customer.get("phone"):
            return Response({"customer": {"phone": ["شماره موبایل الزامی است."]}}, status=status.HTTP_400_BAD_REQUEST)
        user = user_for_guest(customer["phone"])

    recent = Order.objects.filter(phone=customer["phone"], created_at__gte=timezone.now() - timedelta(hours=1))
    if recent.count() >= MAX_ORDERS_PER_PHONE_PER_HOUR:
        raise Throttled(detail="تعداد سفارش‌ها از حد مجاز گذشته است. بعداً دوباره تلاش کنید.")

    try:
        order, token = create_order(
            items=data["items"], user=user, customer=customer, shipping=data["shipping"],
            recipient=data.get("recipient"), note=data["note"]
        )
    except CartProblems as exc:
        problems = [
            {"product": line.product_id, "code": p["code"], "message": p["message"]}
            for line in exc.lines
            for p in line.problems
        ]
        return Response({"items": problems}, status=status.HTTP_400_BAD_REQUEST)

    order = Order.objects.prefetch_related("items").get(pk=order.pk)
    body = {"order": OrderDetailSerializer(order, owner=True).data, "access_token": token}
    return Response(body, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=["orders"],
    summary="My orders",
    description="Signed-in customer's orders, newest first. Guests (even with a token) cannot list orders.",
    responses={200: OrderListItemSerializer(many=True)},
)
class OrderListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrderListItemSerializer

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


SHIPPED_ACTIVE_FOR = timedelta(days=3)


@extend_schema(
    tags=["orders"],
    summary="My latest active order",
    description="Signed-in customer's newest order that is awaiting payment, paid, or being prepared, or shipped less than 3 days ago. Returns null when none exists.",
    responses={200: ActiveOrderSerializer},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def active_order(request):
    # Nothing tells us when the post office delivers, so a shipped order stays "in progress" for a few days only.
    recently_shipped = Q(status=Order.Status.SHIPPED, shipped_at__gte=timezone.now() - SHIPPED_ACTIVE_FOR)
    before_shipping = Q(status__in=[Order.Status.PENDING_PAYMENT, Order.Status.PAID, Order.Status.PROCESSING])
    order = (
        Order.objects.filter(Q(user=request.user) & (before_shipping | recently_shipped))
        .prefetch_related("items")
        .first()
    )
    return Response({"order": OrderSummarySerializer(order).data if order else None})


class OrderTrackingThrottle(SimpleRateThrottle):
    scope = "order_tracking"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": client_ip(request)}


@extend_schema(
    tags=["orders"],
    summary="Track an order by its customer-facing code",
    parameters=[OrderTrackingQuerySerializer],
    responses={
        200: OrderTrackingSerializer,
        400: OpenApiResponse(description="Invalid order code"),
        404: OpenApiResponse(description="Order not found"),
        429: OpenApiResponse(description="Too many tracking requests"),
    },
)
@never_cache
@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([OrderTrackingThrottle])
def track_order(request):
    query = OrderTrackingQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    order = Order.objects.only("status").filter(public_id=query.validated_data["number"]).first()
    if order is None:
        raise Http404
    return Response(OrderTrackingSerializer(order).data)


@extend_schema(
    tags=["orders"],
    summary="One order",
    description=(
        "The signed-in owner gets the full order. Anyone with `?token=<access_token>` gets it without "
        "`customer`, `shipping`, `note` and `payment`. Everything else is 404 (not 403) so order numbers "
        "cannot be probed."
    ),
    parameters=[OpenApiParameter("token", str, required=False, description="Guest access token")],
    responses={200: OrderDetailSerializer, 404: OpenApiResponse(description="Not found or no access")},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def order_detail(request, number):
    order = Order.objects.prefetch_related("items").filter(public_id=number).first()
    if order is None:
        raise Http404
    owner = request.user.is_authenticated and order.user_id == request.user.id
    if not owner and not order.token_is_valid(request.query_params.get("token")):
        raise Http404
    return Response(OrderDetailSerializer(order, owner=owner).data)


@extend_schema(
    tags=["orders"],
    summary="Cancel an unpaid order",
    description="Requires the owner's session or a valid guest access token. Releases reserved stock.",
    request=OrderAccessSerializer,
    responses={
        200: OrderDetailSerializer,
        404: OpenApiResponse(description="Not found or no access"),
        409: OpenApiResponse(
            response=inline_serializer(
                "OrderCancelConflict",
                {
                    "detail": serializers.CharField(),
                    "retry_after": serializers.IntegerField(required=False, help_text="Seconds until cancellation can be retried"),
                },
            ),
            description="Order cannot be cancelled or a payment attempt is within the waiting period",
        ),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def order_cancel(request, number):
    serializer = OrderAccessSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    order = Order.objects.filter(public_id=number).first()
    if order is None:
        raise Http404
    owner = request.user.is_authenticated and order.user_id == request.user.id
    if not owner and not order.token_is_valid(serializer.validated_data.get("access_token")):
        raise Http404
    try:
        order = cancel_order(order, by_customer=True)
    except PaymentInProgress as exc:
        return Response(
            {"detail": "نتیجهٔ پرداخت هنوز مشخص نشده است.", "retry_after": exc.retry_after},
            status=status.HTTP_409_CONFLICT,
        )
    except ValueError:
        return Response({"detail": "این سفارش دیگر قابل لغو نیست."}, status=status.HTTP_409_CONFLICT)
    return Response(OrderDetailSerializer(order, owner=owner).data)
