from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from core.models import City, Province
from core.serializers import PostalCodeField

from .channels import available_channels
from .models import Address, User
from .phone import DIGIT_TABLE, normalize_phone


class PhoneField(serializers.CharField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_phone(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0])


class RequestOTPSerializer(serializers.Serializer):
    phone = PhoneField()
    channel = serializers.CharField(required=False, allow_blank=True)

    def validate_channel(self, value):
        if value and value not in available_channels():
            raise serializers.ValidationError("روش ارسال معتبر نیست.")
        return value or None


class VerifyOTPSerializer(serializers.Serializer):
    phone = PhoneField()
    code = serializers.CharField(max_length=10)

    def validate_code(self, value):
        return value.translate(DIGIT_TABLE).strip()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "phone", "first_name", "last_name", "email", "is_staff")
        read_only_fields = fields


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")


class AddressSerializer(serializers.ModelSerializer):
    province = serializers.PrimaryKeyRelatedField(queryset=Province.objects.all(), error_messages={
        "does_not_exist": "استان نامعتبر است.", "incorrect_type": "استان نامعتبر است."})
    city = serializers.PrimaryKeyRelatedField(queryset=City.objects.all(), error_messages={
        "does_not_exist": "شهر نامعتبر است.", "incorrect_type": "شهر نامعتبر است."})
    address = serializers.CharField(max_length=1000)
    postal_code = PostalCodeField()
    province_name = serializers.CharField(source="province.name", read_only=True)
    city_name = serializers.CharField(source="city.name", read_only=True)

    class Meta:
        model = Address
        fields = ("id", "province", "province_name", "city", "city_name", "address", "postal_code", "created_at")
        read_only_fields = ("id", "created_at")

    def validate(self, attrs):
        province = attrs.get("province", getattr(self.instance, "province", None))
        city = attrs.get("city", getattr(self.instance, "city", None))
        if province and city and city.province_id != province.id:
            raise serializers.ValidationError({"city": "این شهر در استان انتخاب‌شده نیست."})
        return attrs
