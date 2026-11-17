from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Brand, Category, Product, ProductImage
from .icons import stored_icon_url


class ImageUrlMixin(serializers.Serializer):
    image = serializers.SerializerMethodField()

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_image(self, obj):
        return obj.image.url if obj.image else None


class CategorySerializer(ImageUrlMixin, serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True)
    icon_url = serializers.SerializerMethodField()

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_icon_url(self, obj):
        return stored_icon_url(obj.icon)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "image", "icon", "icon_url", "product_count", "seo_title", "seo_description"]


class BrandSerializer(ImageUrlMixin, serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ["id", "name", "slug", "image"]


class ImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["url", "alt"]

    @extend_schema_field(serializers.CharField())
    def get_url(self, obj):
        return obj.image.url


class CategoryRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class ProductListSerializer(serializers.ModelSerializer):
    price = serializers.IntegerField(read_only=True)
    final_price = serializers.IntegerField(read_only=True)
    in_stock = serializers.BooleanField(source="is_in_stock", read_only=True)
    brand = BrandSerializer(read_only=True)
    image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "slug", "price", "sale_price", "final_price", "in_stock", "brand", "image"]

    @extend_schema_field(ImageSerializer(allow_null=True))
    def get_image(self, obj):
        images = list(obj.images.all())
        return ImageSerializer(images[0]).data if images else None


class AttributeSerializer(serializers.Serializer):
    name = serializers.CharField()
    value = serializers.CharField()


class ProductDetailSerializer(ProductListSerializer):
    attributes = AttributeSerializer(many=True, read_only=True)
    images = ImageSerializer(many=True, read_only=True)
    categories = CategoryRefSerializer(many=True, read_only=True)
    seo_title = serializers.SerializerMethodField()
    seo_description = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "sku",
            "barcode",
            "short_description",
            "description",
            "weight_grams",
            "attributes",
            "images",
            "categories",
            "seo_title",
            "seo_description",
            "updated_at",
        ]

    @extend_schema_field(serializers.CharField())
    def get_seo_title(self, obj):
        return obj.seo_title or obj.name

    @extend_schema_field(serializers.CharField())
    def get_seo_description(self, obj):
        return obj.seo_description
