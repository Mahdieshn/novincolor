from dataclasses import dataclass, field


class GatewayError(Exception):
    """The bank could not be reached or answered with an error."""


@dataclass
class PayStart:
    """What the browser must do to reach the bank. `token` is the bank's own id for this payment, if any."""

    method: str  # "GET" or "POST"
    url: str
    fields: dict = field(default_factory=dict)
    token: str = ""


@dataclass
class VerifyResult:
    ok: bool
    reference: str = ""  # the bank's receipt / tracking number
    raw: dict = field(default_factory=dict)


class Gateway:
    code = ""
    label = ""

    def start(self, payment, callback_url) -> PayStart:
        """Ask the bank for a payment session. `payment.amount` is in toman; convert with `core.money.toman_to_rial` if the bank wants rial."""
        raise NotImplementedError

    def payment_id(self, params):
        """Given the parameters the bank sent back, return our Payment id (int) or None."""
        raise NotImplementedError

    def verify(self, payment, params) -> VerifyResult:
        """Confirm with the bank (server to server). Never trust `params` alone."""
        raise NotImplementedError
