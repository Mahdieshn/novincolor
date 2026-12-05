from urllib.parse import urlencode

from .base import Gateway, PayStart, VerifyResult


class DevGateway(Gateway):
    """A fake bank for local development (only works when DEBUG=True).

    start() sends the browser to a tiny backend page with "pay" and "fail" buttons;
    those buttons call the normal callback, so the whole flow is exercised.
    """

    code = "dev"
    label = "درگاه آزمایشی (فقط محیط توسعه)"

    def start(self, payment, callback_url):
        query = urlencode({"payment": payment.pk, "callback": callback_url})
        return PayStart(method="GET", url=f"/api/payments/dev-bank/?{query}", token=f"dev-{payment.pk}")

    def payment_id(self, params):
        try:
            return int(params.get("payment"))
        except (TypeError, ValueError):
            return None

    def verify(self, payment, params):
        ok = params.get("result") == "ok"
        return VerifyResult(ok=ok, reference=f"DEV{payment.pk}" if ok else "", raw=dict(params))
