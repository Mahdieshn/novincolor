import re

from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema_field, inline_serializer
from rest_framework import serializers

from accounts.phone import DIGIT_TABLE, normalize_phone
from catalog.serializers import ImageSerializer
from core.models import City, Province
from core.serializers import PostalCodeField

from .cart import MAX_LINES, MAX_QUANTITY
from .models import PUBLIC_ID_ALPHABET, PUBLIC_ID_LENGTH, Order, OrderItem


class OrderAccessSerializer(serializers.Serializer):
    access_token = serializers.CharField(required=False, allow_blank=True, help_text="Guest order access token")


class OrderTrackingQuerySerializer(serializers.Serializer):
    number = serializers.CharField()

    def validate_number(self, value):
        number = value.translate(DIGIT_TABLE).upper()
        if not re.fullmatch(rf"[{PUBLIC_ID_ALPHABET}]{{{PUBLIC_ID_LENGTH}}}", number):
            raise serializers.ValidationError("کد سفارش را با قالب ۸ کاراکتری وارد کنید.")
        return number


class OrderTrackingSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(read_only=True)

    class Meta:
        model = Order
        fields = ["status", "status_label"]


class CartLineInSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY)
    price = serializers.IntegerField(
        min_value=0,
        required=False,
        help_text="Unit price the shopper last saw (toman). If it is out of date the line gets price_changed.",
    )


class CartValidateInSerializer(serializers.Serializer):
    items = CartLineInSerializer(many=True, allow_empty=False, max_length=MAX_LINES)

    def validate_items(self, items):
        ids = [item["product"] for item in items]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("هر محصول را فقط یک بار در سبد بفرستید.")
        return items


class CartProblemSerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=["unavailable", "out_of_stock", "insufficient_stock", "price_changed"])
    message = serializers.CharField()


class CartLineOutSerializer(serializers.Serializer):
    """Everything except `product`, `quantity`, `max_quantity` and `problems` is null for an unavailable product."""

    product = serializers.IntegerField()
    name = serializers.CharField(allow_null=True)
    slug = serializers.CharField(allow_null=True)
    image = ImageSerializer(allow_null=True)
    unit_price = serializers.IntegerField(allow_null=True)
    quantity = serializers.IntegerField()
    line_total = serializers.IntegerField(allow_null=True)
    max_quantity = serializers.IntegerField()
    problems = CartProblemSerializer(many=True)


class CartOutSerializer(serializers.Serializer):
    items = CartLineOutSerializer(many=True)
    subtotal = serializers.IntegerField()
    has_problems = serializers.BooleanField()


def serialize_cart(result):
    """Plain dict for a CartResult (kept explicit so the JSON shape is easy to see)."""
    items = []
    for line in result.lines:
        product = line.product
        images = list(product.images.all()) if product else []
        items.append(
            {
                "product": line.product_id,
                "name": product.name if product else None,
                "slug": product.slug if product else None,
                "image": ImageSerializer(images[0]).data if images else None,
                "unit_price": line.unit_price,
                "quantity": line.quantity,
                "line_total": line.line_total,
                "max_quantity": line.max_quantity,
                "problems": line.problems,
            }
        )
    return {"items": items, "subtotal": result.subtotal, "has_problems": result.has_problems}


# ---- checkout ------------------------------------------------------------


class PhoneField(serializers.CharField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_phone(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0])


class CustomerSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = PhoneField(required=False, help_text="Required for guests; ignored when signed in.")


class RecipientSerializer(serializers.Serializer):
    """Someone other than the customer who will receive the parcel."""

    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = PhoneField()


class ShippingSerializer(serializers.Serializer):
    province = serializers.PrimaryKeyRelatedField(queryset=Province.objects.all(), error_messages={
        "does_not_exist": "استان نامعتبر است.", "incorrect_type": "استان نامعتبر است."})
    city = serializers.PrimaryKeyRelatedField(queryset=City.objects.all(), error_messages={
        "does_not_exist": "شهر نامعتبر است.", "incorrect_type": "شهر نامعتبر است."})
    address = serializers.CharField(max_length=1000)
    postal_code = PostalCodeField()

    def validate(self, attrs):
        if attrs["city"].province_id != attrs["province"].id:
            raise serializers.ValidationError({"city": "این شهر در استان انتخاب‌شده نیست."})
        return attrs


class CheckoutInSerializer(CartValidateInSerializer):
    customer = CustomerSerializer()
    shipping = ShippingSerializer()
    recipient = RecipientSerializer(
        required=False, help_text="Send only when the order goes to someone else; omit to deliver to the customer."
    )
    note = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


# ---- orders --------------------------------------------------------------

class OrderItemSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    line_total = serializers.IntegerField()

    class Meta:
        model = OrderItem
        fields = ["product", "name", "slug", "image", "unit_price", "quantity", "line_total"]

    @extend_schema_field(ImageSerializer(allow_null=True))
    def get_image(self, obj):
        url = obj.image_url
        return {"url": url, "alt": obj.name} if url else None


class OrderSummarySerializer(serializers.ModelSerializer):
    # The customer-facing random code. The internal sequential number (Order.number) is never exposed.
    number = serializers.CharField(source="public_id", read_only=True)
    status_label = serializers.CharField()
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["number", "status", "status_label", "created_at", "total", "items_count"]

    def get_items_count(self, obj) -> int:
        return sum(i.quantity for i in obj.items.all())


class OrderPreviewItemSerializer(serializers.Serializer):
    name = serializers.CharField()
    image_url = serializers.CharField(allow_null=True)


class OrderListItemSerializer(OrderSummarySerializer):
    items_preview = serializers.SerializerMethodField()

    class Meta(OrderSummarySerializer.Meta):
        fields = OrderSummarySerializer.Meta.fields + ["items_preview"]

    @extend_schema_field(OrderPreviewItemSerializer(many=True))
    def get_items_preview(self, obj):
        distinct_items = {}
        for item in obj.items.all():
            if item.product_id is not None:
                key = ("product", item.product_id)
            elif item.slug:
                key = ("slug", item.slug)
            else:
                key = ("name", item.name)
            distinct_items.setdefault(key, item)

        return OrderPreviewItemSerializer(distinct_items.values(), many=True).data


class ActiveOrderSerializer(serializers.Serializer):
    order = OrderSummarySerializer(allow_null=True)


OrderCustomer = inline_serializer(
    "OrderCustomer",
    {"first_name": serializers.CharField(), "last_name": serializers.CharField(), "phone": serializers.CharField()},
)
OrderShipping = inline_serializer(
    "OrderShipping",
    {
        "province": serializers.CharField(),
        "city": serializers.CharField(),
        "address": serializers.CharField(),
        "postal_code": serializers.CharField(),
    },
)
OrderRecipient = inline_serializer(
    "OrderRecipient",
    {"first_name": serializers.CharField(), "last_name": serializers.CharField(), "phone": serializers.CharField()},
    allow_null=True,
)
OrderPayment = inline_serializer(
    "OrderPayment",
    {"gateway": serializers.CharField(), "reference": serializers.CharField()},
    allow_null=True,
)


class OrderDetailSerializer(OrderSummarySerializer):
    """`customer`, `shipping`, `note` and `payment` are present only for the signed-in owner."""

    items = OrderItemSerializer(many=True)
    customer = serializers.SerializerMethodField()
    shipping = serializers.SerializerMethodField()
    recipient = serializers.SerializerMethodField()
    payment = serializers.SerializerMethodField()

    class Meta(OrderSummarySerializer.Meta):
        fields = OrderSummarySerializer.Meta.fields + [
            "paid_at",
            "tracking_code",
            "subtotal",
            "shipping_cost",
            "items",
            "customer",
            "shipping",
            "recipient",
            "note",
            "payment",
        ]

    def __init__(self, *args, owner=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not owner:
            for name in ("customer", "shipping", "recipient", "note", "payment"):
                self.fields.pop(name)

    @extend_schema_field(OrderCustomer)
    def get_customer(self, obj):
        return {"first_name": obj.first_name, "last_name": obj.last_name, "phone": obj.phone}

    @extend_schema_field(OrderShipping)
    def get_shipping(self, obj):
        return {"province": obj.province, "city": obj.city, "address": obj.address, "postal_code": obj.postal_code}

    @extend_schema_field(OrderRecipient)
    def get_recipient(self, obj):
        if not obj.has_other_recipient:
            return None
        return {"first_name": obj.recipient_first_name, "last_name": obj.recipient_last_name, "phone": obj.recipient_phone}

    @extend_schema_field(OrderPayment)
    def get_payment(self, obj):
        if not obj.payment_gateway:
            return None
        return {"gateway": obj.payment_gateway, "reference": obj.payment_reference}


class CheckoutOutSerializer(serializers.Serializer):
    order = OrderDetailSerializer()
    access_token = serializers.CharField(help_text="Shown once; valid 24 hours.")


class CheckoutProblemLineSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    code = serializers.ChoiceField(choices=["unavailable", "out_of_stock", "insufficient_stock", "price_changed"])
    message = serializers.CharField()
