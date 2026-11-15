from rest_framework import serializers

from accounts.phone import DIGIT_TABLE

from .models import City, Province


class PostalCodeField(serializers.CharField):
    """Optional: an empty value is fine, a filled one must be 10 digits."""

    def __init__(self, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("allow_blank", True)
        kwargs.setdefault("default", "")
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        value = super().to_internal_value(data).translate(DIGIT_TABLE).strip()
        if value and not (len(value) == 10 and value.isdigit()):
            raise serializers.ValidationError("کد پستی باید ۱۰ رقم باشد.")
        return value


class CitySerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = ["id", "name"]


class ProvinceSerializer(serializers.ModelSerializer):
    cities = CitySerializer(many=True, read_only=True)

    class Meta:
        model = Province
        fields = ["id", "name", "cities"]
