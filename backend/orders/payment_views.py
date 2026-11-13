import logging
from urllib.parse import urlencode

from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.utils.html import escape
from django.views.decorators.csrf import csrf_exempt
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Order, Payment
from .payment_flow import NotPayable, settle_payment, start_payment
from .payments import GatewayError, enabled_codes, get_gateway

log = logging.getLogger(__name__)


class PayInSerializer(serializers.Serializer):
    gateway = serializers.CharField()
    access_token = serializers.CharField(required=False, allow_blank=True, help_text="Guests only")


PayOutSerializer = inline_serializer(
    "PayStart",
    {
        "method": serializers.ChoiceField(choices=["GET", "POST"]),
        "url": serializers.CharField(),
        "fields": serializers.DictField(child=serializers.CharField()),
    },
)


@extend_schema(
    tags=["payment"],
    summary="Start paying an order",
    description=(
        "Returns how to send the browser to the bank: for `GET` set `location.href = url`; for `POST` submit "
        "a hidden form to `url` with `fields`. The bank later returns the browser to the backend, which "
        "redirects to `/payment/result?order=&status=&token=`. Owner (session) or `access_token` required."
    ),
    request=PayInSerializer,
    responses={
        200: PayOutSerializer,
        400: OpenApiResponse(description="Unknown or disabled gateway"),
        404: OpenApiResponse(description="Unknown order or no access"),
        409: OpenApiResponse(description="Order is not waiting for payment"),
        502: OpenApiResponse(description="Gateway unreachable"),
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
    gateway = get_gateway(serializer.validated_data["gateway"])
    if gateway is None:
        return Response({"gateway": ["درگاه نامعتبر است."]}, status=status.HTTP_400_BAD_REQUEST)
    try:
        start = start_payment(order, gateway)
    except NotPayable:
        return Response({"detail": "این سفارش در انتظار پرداخت نیست."}, status=status.HTTP_409_CONFLICT)
    except GatewayError:
        log.exception("Gateway %s failed to start payment for %s", gateway.code, order.number)
        return Response({"detail": "ارتباط با درگاه برقرار نشد. دوباره تلاش کنید."}, status=status.HTTP_502_BAD_GATEWAY)
    return Response({"method": start.method, "url": start.url, "fields": start.fields})


def _result_redirect(order, outcome):
    query = {"status": outcome}
    if order is not None:
        query["order"] = order.public_id
        query["token"] = order.issue_access_token()  # fresh 24h read-only token for the result page
    return HttpResponseRedirect("/payment/result?" + urlencode(query))


@csrf_exempt  # the bank posts here; authenticity comes from verifying with the bank, not from a cookie
def payment_callback(request, gateway_code):
    gateway = get_gateway(gateway_code)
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
