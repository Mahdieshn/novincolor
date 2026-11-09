from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .channels import available_channels
from .models import User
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
