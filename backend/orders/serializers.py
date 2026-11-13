from rest_framework import serializers

from catalog.serializers import ImageSerializer

from .cart import MAX_LINES, MAX_QUANTITY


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
