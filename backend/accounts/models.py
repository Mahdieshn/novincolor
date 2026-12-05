from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone

from .phone import normalize_phone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, phone, password, **extra_fields):
        phone = normalize_phone(phone)
        user = self.model(phone=phone, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(phone, password, **extra_fields)

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("phone_verified", True)
        return self._create_user(phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Customers and staff share this table; staff have is_staff=True."""

    phone = models.CharField("شماره موبایل", max_length=11, unique=True)
    first_name = models.CharField("نام", max_length=150, blank=True)
    last_name = models.CharField("نام خانوادگی", max_length=150, blank=True)
    email = models.EmailField("ایمیل", blank=True)
    # True only after the owner proved the number with an OTP. Users created
    # from a guest checkout stay unverified and cannot log in until then.
    phone_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    legacy_id = models.PositiveIntegerField(null=True, blank=True, unique=True, editable=False)
    legacy_billing = models.JSONField("اطلاعات مشتری در ووکامرس", default=dict, blank=True, editable=False)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"

    def __str__(self):
        return self.phone

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class OTP(models.Model):
    """A one-time login code. Only a keyed hash of the code is stored."""

    phone = models.CharField(max_length=11, db_index=True)
    channel = models.CharField(max_length=20)
    code_hash = models.CharField(max_length=64)
    ip = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.phone} via {self.channel} at {self.created_at:%Y-%m-%d %H:%M}"


class Address(models.Model):
    """A delivery address a customer saved for next time. Orders copy it, they never point at it."""

    MAX_PER_USER = 10

    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="کاربر", on_delete=models.CASCADE, related_name="addresses")
    province = models.ForeignKey("core.Province", verbose_name="استان", on_delete=models.CASCADE, related_name="+")
    city = models.ForeignKey("core.City", verbose_name="شهر", on_delete=models.CASCADE, related_name="+")
    address = models.TextField("نشانی")
    postal_code = models.CharField("کد پستی", max_length=10, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "نشانی"
        verbose_name_plural = "نشانی‌ها"

    def __str__(self):
        return f"{self.province.name}، {self.city.name}، {self.address[:40]}"
