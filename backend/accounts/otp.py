import hashlib
import hmac
import secrets
import string
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .channels import OTPDeliveryError, get_channel
from .models import OTP


class OTPError(Exception):
    """Base class; ``message`` is safe to show to the user."""

    message = "خطا"

    def __str__(self):
        return self.message


class OTPThrottled(OTPError):
    def __init__(self, retry_after: int):
        self.retry_after = max(int(retry_after), 1)
        self.message = "تعداد درخواست‌ها زیاد است. کمی بعد دوباره تلاش کنید."


class InvalidOTP(OTPError):
    message = "کد واردشده نادرست یا منقضی شده است."


class OTPSendFailed(OTPError):
    message = "ارسال کد با مشکل روبه‌رو شد. دوباره تلاش کنید."


def _hash(phone: str, code: str) -> str:
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def _generate_code() -> str:
    return "".join(secrets.choice(string.digits) for _ in range(settings.OTP_LENGTH))


def _seconds_until(moment, now) -> int:
    return int((moment - now).total_seconds()) + 1


def request_otp(phone: str, channel: str | None = None, ip: str | None = None) -> int:
    """Create and send a code. Returns the resend cooldown in seconds."""
    now = timezone.now()
    cooldown = timedelta(seconds=settings.OTP_RESEND_COOLDOWN)
    window = timedelta(hours=1)

    recent = OTP.objects.filter(phone=phone, created_at__gte=now - window).order_by("created_at")
    last = recent.last()
    if last and now - last.created_at < cooldown:
        raise OTPThrottled(_seconds_until(last.created_at + cooldown, now))
    if recent.count() >= settings.OTP_MAX_PER_PHONE_HOUR:
        raise OTPThrottled(_seconds_until(recent.first().created_at + window, now))
    if ip:
        by_ip = OTP.objects.filter(ip=ip, created_at__gte=now - window).order_by("created_at")
        if by_ip.count() >= settings.OTP_MAX_PER_IP_HOUR:
            raise OTPThrottled(_seconds_until(by_ip.first().created_at + window, now))

    sender = get_channel(channel)
    code = _generate_code()
    otp = OTP.objects.create(
        phone=phone,
        channel=sender.name or (channel or settings.OTP_DEFAULT_CHANNEL),
        code_hash=_hash(phone, code),
        ip=ip,
        expires_at=now + timedelta(seconds=settings.OTP_TTL),
    )
    try:
        sender.send(phone, code)
    except OTPDeliveryError:
        otp.delete()  # a failed delivery must not eat the user's cooldown
        raise OTPSendFailed()
    return settings.OTP_RESEND_COOLDOWN


def verify_otp(phone: str, code: str) -> None:
    """Raise InvalidOTP unless ``code`` matches the latest live code for ``phone``."""
    now = timezone.now()
    with transaction.atomic():
        otp = (
            OTP.objects.select_for_update()
            .filter(phone=phone, used_at__isnull=True, expires_at__gt=now)
            .order_by("-created_at")
            .first()
        )
        if otp is None or otp.attempts >= settings.OTP_MAX_ATTEMPTS:
            raise InvalidOTP()
        # Count the attempt before comparing so a wrong guess is never free.
        # The exception is raised after the block: raising inside would roll the count back.
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        matched = hmac.compare_digest(otp.code_hash, _hash(phone, code))
        if matched:
            OTP.objects.filter(phone=phone, used_at__isnull=True).update(used_at=now)
    if not matched:
        raise InvalidOTP()
