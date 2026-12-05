import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.files.storage import default_storage
from django.db import models
from django.utils import timezone

TOKEN_LIFETIME = timedelta(hours=24)
FIRST_ORDER_NUMBER = 1000  # the first order (pk 1) gets number 1000
# No 0/O/1/I/L: the code is read aloud and typed by customers.
PUBLIC_ID_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
PUBLIC_ID_LENGTH = 8


def new_public_id():
    return "".join(secrets.choice(PUBLIC_ID_ALPHABET) for _ in range(PUBLIC_ID_LENGTH))


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "در انتظار پرداخت"
        PAID = "paid", "پرداخت‌شده"
        PROCESSING = "processing", "در حال آماده‌سازی"
        SHIPPED = "shipped", "ارسال‌شده"
        CANCELLED = "cancelled", "لغوشده"

    # "1245". Derived from the primary key right after insert, so it is unique, short and in order.
    # INTERNAL: only staff (admin, exports, logs) see it. Customers must never get it, or they could
    # count our orders.
    number = models.CharField("شماره سفارش", max_length=20, unique=True, null=True, blank=True)
    # "K3J9XQ2M". Random code that customers see (API `number`, URLs, SMS). Not guessable, but still
    # not a credential: guests need `access_token` to read an order.
    public_id = models.CharField("کد سفارش مشتری", max_length=12, unique=True, editable=False, default=new_public_id)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="مشتری", on_delete=models.PROTECT, related_name="orders"
    )
    status = models.CharField("وضعیت", max_length=20, choices=Status.choices, default=Status.PENDING_PAYMENT, db_index=True)

    # Snapshot of who ordered and where to ship, as typed at checkout.
    first_name = models.CharField("نام", max_length=150)
    last_name = models.CharField("نام خانوادگی", max_length=150)
    phone = models.CharField("موبایل", max_length=11, db_index=True)
    # Names are a snapshot (printed on invoices, kept if a city is renamed or removed); the `_ref`
    # keys point at the standard rows when the order was placed through checkout. Old and imported
    # orders only have the names.
    province = models.CharField("استان", max_length=100)
    city = models.CharField("شهر", max_length=100)
    province_ref = models.ForeignKey(
        "core.Province", verbose_name="استان (استاندارد)", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+", editable=False,
    )
    city_ref = models.ForeignKey(
        "core.City", verbose_name="شهر (استاندارد)", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+", editable=False,
    )
    address = models.TextField("نشانی")
    postal_code = models.CharField("کد پستی", max_length=10, blank=True)
    # Filled only when the parcel goes to someone other than the customer; all blank = the customer.
    recipient_first_name = models.CharField("نام تحویل‌گیرنده", max_length=150, blank=True)
    recipient_last_name = models.CharField("نام خانوادگی تحویل‌گیرنده", max_length=150, blank=True)
    recipient_phone = models.CharField("موبایل تحویل‌گیرنده", max_length=11, blank=True)
    note = models.TextField("توضیحات مشتری", blank=True)

    subtotal = models.PositiveIntegerField("جمع اقلام (تومان)")
    shipping_cost = models.PositiveIntegerField("هزینه ارسال (تومان)", default=0)
    total = models.PositiveIntegerField("مبلغ نهایی (تومان)")

    automatic_payment_gateway = models.CharField(max_length=20, blank=True, editable=False)
    payment_gateway = models.CharField("درگاه", max_length=20, blank=True)
    payment_reference = models.CharField("شناسه پرداخت", max_length=100, blank=True)
    paid_at = models.DateTimeField("زمان پرداخت", null=True, blank=True)
    tracking_code = models.CharField("کد رهگیری مرسوله", max_length=50, blank=True)
    # Set when an admin moves the order to "shipped"; the dashboard stops treating it as in progress a few days later.
    shipped_at = models.DateTimeField("زمان ارسال", null=True, blank=True)

    # Only a hash of the guest token is stored; the token itself is shown once.
    access_token_hash = models.CharField(max_length=64, blank=True, editable=False)
    access_token_expires_at = models.DateTimeField(null=True, blank=True, editable=False)

    created_at = models.DateTimeField("تاریخ ثبت", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # WooCommerce order id, kept until the legacy shop is shut down.
    legacy_id = models.PositiveIntegerField(null=True, blank=True, unique=True, editable=False)
    legacy_details = models.JSONField("جزئیات ووکامرس", default=dict, blank=True, editable=False)

    class Meta:
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total=models.F("subtotal") + models.F("shipping_cost")),
                name="order_total_is_subtotal_plus_shipping",
            )
        ]

    def __str__(self):
        return self.number or f"#{self.pk}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = str(FIRST_ORDER_NUMBER + self.pk - 1)
            super().save(update_fields=["number"])

    @property
    def has_other_recipient(self):
        return bool(self.recipient_phone)

    @property
    def status_label(self):
        return self.Status(self.status).label

    def issue_access_token(self):
        """Create a new guest token, store its hash, return the plain token (only chance to see it)."""
        token = secrets.token_urlsafe(32)
        self.access_token_hash = hash_token(token)
        self.access_token_expires_at = timezone.now() + TOKEN_LIFETIME
        self.save(update_fields=["access_token_hash", "access_token_expires_at"])
        return token

    def token_is_valid(self, token):
        if not token or not self.access_token_hash or not self.access_token_expires_at:
            return False
        if self.access_token_expires_at < timezone.now():
            return False
        return secrets.compare_digest(self.access_token_hash, hash_token(token))


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    # Nullable so deleting a product never destroys order history; the rest is a snapshot.
    product = models.ForeignKey("catalog.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    name = models.CharField("نام", max_length=255)
    slug = models.CharField(max_length=255, blank=True)
    image = models.CharField("تصویر", max_length=255, blank=True, help_text="Path inside media storage")
    unit_price = models.PositiveIntegerField("قیمت واحد (تومان)")
    quantity = models.PositiveIntegerField("تعداد")

    class Meta:
        verbose_name = "قلم سفارش"
        verbose_name_plural = "اقلام سفارش"
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} × {self.quantity}"

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    @property
    def image_url(self):
        return default_storage.url(self.image) if self.image else None


class PaymentGatewayRotation(models.Model):
    """The last automatically assigned gateway, shared by all backend workers."""

    last_gateway = models.CharField(max_length=20, blank=True)


class Payment(models.Model):
    """One attempt to pay an order. An order can have several (failed attempts, retries)."""

    class Status(models.TextChoices):
        INITIATED = "initiated", "شروع‌شده"
        SUCCEEDED = "succeeded", "موفق"
        FAILED = "failed", "ناموفق"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    gateway = models.CharField("درگاه", max_length=20)
    amount = models.PositiveIntegerField("مبلغ (تومان)")
    status = models.CharField("وضعیت", max_length=12, choices=Status.choices, default=Status.INITIATED, db_index=True)
    token = models.CharField("شناسه نزد بانک", max_length=200, blank=True)
    reference = models.CharField("شماره پیگیری", max_length=100, blank=True)
    raw = models.JSONField("پاسخ بانک", default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    # Money arrived for an order that was not waiting for it (cancelled meanwhile, or paid twice): refund by hand.
    needs_refund = models.BooleanField("نیاز به بازگشت وجه", default=False, db_index=True)

    class Meta:
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.order} / {self.gateway} / {self.status}"
