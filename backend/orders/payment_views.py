import logging
from urllib.parse import urlencode

from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.html import escape
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_safe
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Order, Payment
from .payment_flow import InvalidGateway, NoActiveGateways, NotPayable, settle_payment, start_payment
from .payments import GatewayError, PayStart, REGISTRY, can_simulate_payment, enabled_codes, get_callback_gateway
from .payments.dev import DevGateway

log = logging.getLogger(__name__)


class PayInSerializer(serializers.Serializer):
    gateway = serializers.CharField(required=False, help_text="Omit for automatic gateway assignment")
    access_token = serializers.CharField(required=False, allow_blank=True, help_text="Guests only")


PayOutSerializer = inline_serializer(
    "PayStart",
    {
        "method": serializers.ChoiceField(choices=["GET", "POST"]),
        "url": serializers.CharField(),
        "fields": serializers.DictField(child=serializers.CharField()),
    },
)


PaymentGatewaySerializer = inline_serializer(
    "PaymentGateway",
    {
        "code": serializers.CharField(),
        "label": serializers.CharField(),
        "manual_only": serializers.BooleanField(required=False, help_text="Select this gateway explicitly"),
    },
    many=True,
)


@extend_schema(tags=["payment"], summary="List active payment gateways", responses=PaymentGatewaySerializer)
@never_cache
@api_view(["GET"])
@permission_classes([AllowAny])
def payment_gateways(request):
    gateways = [{"code": code, "label": REGISTRY[code].label or code} for code in enabled_codes()]
    if can_simulate_payment(request.user):
        gateways.append({"code": DevGateway.code, "label": "درگاه آزمایشی", "manual_only": True})
    return Response(gateways)


@extend_schema(
    tags=["payment"],
    summary="Start paying an order",
    description=(
        "Returns how to send the browser to the bank: for `GET` set `location.href = url`; for `POST` submit "
        "a hidden form to `url` with `fields`. The bank later returns the browser to the backend, which "
        "redirects to `/payment/result?order=&status=&token=`. Owner (session) or `access_token` required. "
        "Omit `gateway` to assign a gateway in round-robin order. Retries reuse that assignment while it is active."
    ),
    request=PayInSerializer,
    responses={
        200: PayOutSerializer,
        400: OpenApiResponse(description="Unknown or disabled gateway"),
        404: OpenApiResponse(description="Unknown order or no access"),
        409: OpenApiResponse(description="Order is not waiting for payment"),
        502: OpenApiResponse(description="Gateway unreachable"),
        503: OpenApiResponse(description="No active gateways"),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def pay(request, number):
    serializer = PayInSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    order = Order.objects.filter(public_id=number).first()
    if order is None:
        raise Http404
    owner = request.user.is_authenticated and order.user_id == request.user.id
    if not owner and not order.token_is_valid(serializer.validated_data.get("access_token")):
        raise Http404
    gateway_code = serializer.validated_data.get("gateway")
    try:
        if gateway_code == DevGateway.code and owner and can_simulate_payment(request.user):
            if order.status != Order.Status.PENDING_PAYMENT:
                raise NotPayable
            query = urlencode({"order": order.public_id})
            start = PayStart(method="GET", url=f"{reverse('payment-simulation')}?{query}")
        else:
            start = start_payment(order, gateway_code)
    except InvalidGateway:
        return Response({"gateway": ["درگاه نامعتبر است."]}, status=status.HTTP_400_BAD_REQUEST)
    except NoActiveGateways:
        return Response({"detail": "پرداخت آنلاین در حال حاضر در دسترس نیست."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except NotPayable:
        return Response({"detail": "این سفارش در انتظار پرداخت نیست."}, status=status.HTTP_409_CONFLICT)
    except GatewayError:
        return Response({"detail": "ارتباط با درگاه برقرار نشد. دوباره تلاش کنید."}, status=status.HTTP_502_BAD_GATEWAY)
    return Response({"method": start.method, "url": start.url, "fields": start.fields})


@never_cache
@require_safe
def payment_simulation(request):
    if not can_simulate_payment(request.user):
        raise Http404
    order = get_object_or_404(
        Order, public_id=request.GET.get("order"), user=request.user, status=Order.Status.PENDING_PAYMENT
    )
    return render(request, "orders/payment_simulation.html", {"order": order, "result": request.GET.get("result")})


def _result_redirect(order, outcome):
    query = {"status": outcome}
    if order is not None:
        query["order"] = order.public_id
        query["token"] = order.issue_access_token()  # fresh 24h read-only token for the result page
    return HttpResponseRedirect("/payment/result?" + urlencode(query))


@csrf_exempt  # the bank posts here; authenticity comes from verifying with the bank, not from a cookie
def payment_callback(request, gateway_code):
    gateway = get_callback_gateway(gateway_code)
    if gateway is None:
        raise Http404
    params = {**request.GET.dict(), **request.POST.dict()}
    payment_id = gateway.payment_id(params)
    try:
        payment = settle_payment(payment_id, gateway, params) if payment_id else None
    except GatewayError:
        log.exception("Gateway %s verify failed", gateway_code)
        payment = None
    if payment is None:
        return _result_redirect(None, "failed")
    ok = payment.status == Payment.Status.SUCCEEDED
    return _result_redirect(payment.order, "success" if ok else "failed")


def dev_bank(request):
    """The fake bank page (DEBUG only)."""
    if not settings.DEBUG:
        raise Http404
    payment = Payment.objects.filter(pk=request.GET.get("payment"), gateway="dev").select_related("order").first()
    if payment is None:
        raise Http404
    base = f"{request.GET.get('callback', '')}?payment={payment.pk}&result="
    html = (
        '<!doctype html><meta charset="utf-8"><body dir="rtl" style="font-family:sans-serif;max-width:30rem;margin:3rem auto">'
        f"<h2>بانک آزمایشی</h2><p>سفارش {escape(payment.order.public_id)} — مبلغ {payment.amount:,} تومان</p>"
        f'<p><a href="{escape(base)}ok">پرداخت موفق</a> | <a href="{escape(base)}fail">پرداخت ناموفق</a></p>'
    )
    return HttpResponse(html)
