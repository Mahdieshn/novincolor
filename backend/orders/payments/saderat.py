"""Bank Saderat (Sepehr / Shaparak "mabna" IPG with token).

Ported from the bank's PHP sample (php-IPG2-token). The flow:

1. start:   POST GetToken (Amount in RIAL, callbackURL, InvoiceID, TerminalID, Payload)
            -> {"Status": 0, "Accesstoken": "..."}
2. browser: POST form to /pay with TerminalID and token  (returned to the frontend as method/url/fields)
3. bank:    POSTs the browser back to our callback with respcode, invoiceid, amount, digitalreceipt, rrn, ...
4. verify:  if respcode == 0, POST Advice (digitalreceipt, Tid) -> {"Status": "Ok", "ReturnId": <amount>}
            The payment counts only if Status is "Ok" and ReturnId equals the amount WE stored.

Differences from the sample, on purpose: TLS certificates are verified (the sample turned that off);
the amount is compared with our own order, not with the amount the browser posted back; the invoice id
is our Payment id, and terminal and invoice in the callback must match what we sent.
"""

from django.conf import settings

from core.money import toman_to_rial

from .base import Gateway, GatewayError, PayStart, VerifyResult
from .http import post_form

# Default host, pay URL (port 8080, no path) and the hidden field getMethod=1 are copied from the plugin that
# works on the live WordPress shop today. The bank's PHP sample uses mabna.shaparak.ir and /pay instead.
# getMethod=1 most likely tells the bank to return the browser to the callback with GET (that plugin reads
# GET and POST alike); our callback view accepts both.
# Same API either way, so the host is a setting (SADERAT_HOST). Use the one the bank tells you.


def token_url():
    return f"https://{settings.SADERAT_HOST}:8081/V1/PeymentApi/GetToken"


def pay_url():
    return f"https://{settings.SADERAT_HOST}:8080"


def advice_url():
    return f"https://{settings.SADERAT_HOST}:8081/V1/PeymentApi/Advice"


def _get(data, key):
    """JSON keys from the bank are not consistently cased; read them case-insensitively."""
    for k, v in data.items():
        if k.lower() == key.lower():
            return v
    return None


class SaderatGateway(Gateway):
    code = "saderat"
    label = "بانک صادرات"

    @property
    def terminal_id(self):
        terminal = settings.SADERAT_TERMINAL_ID
        if not terminal:
            raise GatewayError("SADERAT_TERMINAL_ID is not configured.")
        return terminal

    def start(self, payment, callback_url):
        data = post_form(
            token_url(),
            {
                "Amount": toman_to_rial(payment.amount),
                "callbackURL": callback_url,
                "InvoiceID": payment.pk,
                "TerminalID": self.terminal_id,
                "Payload": "",
            },
        )
        token = _get(data, "Accesstoken")
        if not token or str(_get(data, "Status")) != "0":
            raise GatewayError(f"Saderat did not issue a token: {data}")
        return PayStart(method="POST", url=pay_url(), fields={"TerminalID": self.terminal_id, "getMethod": "1", "token": token}, token=token)

    def payment_id(self, params):
        try:
            return int(params.get("invoiceid"))
        except (TypeError, ValueError):
            return None

    def verify(self, payment, params):
        raw = {k: v for k, v in params.items() if k != "cardnumber"}  # keep the card number out of our database
        if str(params.get("respcode")) != "0":
            return VerifyResult(ok=False, raw=raw)
        if params.get("terminalid") != self.terminal_id or params.get("invoiceid") != str(payment.pk):
            return VerifyResult(ok=False, raw={**raw, "mismatch": True})
        receipt = params.get("digitalreceipt")
        if not receipt:
            return VerifyResult(ok=False, raw=raw)
        advice = post_form(advice_url(), {"digitalreceipt": receipt, "Tid": self.terminal_id})
        raw["advice"] = advice
        returned = _get(advice, "ReturnId")
        ok = _get(advice, "Status") == "Ok" and str(returned) == str(toman_to_rial(payment.amount))
        return VerifyResult(ok=ok, reference=str(params.get("rrn") or params.get("tracenumber") or ""), raw=raw)
