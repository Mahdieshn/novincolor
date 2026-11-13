from django.db.models import Count, Q
from django.db.models.functions import Coalesce
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError

from .models import Brand, Category, Product
from .serializers import (
    BrandSerializer,
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)

ORDERINGS = {
    "default": ["sort_order", "-id"],
    "newest": ["-created_at", "-id"],
    "price": ["_final_price", "id"],
    "-price": ["-_final_price", "id"],
}


def _int_param(params, name):
    value = params.get(name)
    if value in (None, ""):
        return None
    try:
        number = int(value)
    except ValueError:
        raise ValidationError({name: "عدد صحیح وارد کنید."}) from None
    if number < 0:
        raise ValidationError({name: "عدد نباید منفی باشد."})
    return number


def active_products():
    return (
        Product.objects.filter(status=Product.Status.ACTIVE)
        .select_related("brand")
        .prefetch_related("images", "categories")
        .annotate(_final_price=Coalesce("sale_price", "price"))
    )


@extend_schema(tags=["catalog"], summary="List categories (not paginated)")
class CategoryListView(generics.ListAPIView):
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(
            product_count=Count("products", filter=Q(products__status=Product.Status.ACTIVE))
        )


@extend_schema(tags=["catalog"], summary="List brands (not paginated)")
class BrandListView(generics.ListAPIView):
    serializer_class = BrandSerializer
    pagination_class = None
    queryset = Brand.objects.all()


@extend_schema(
    tags=["catalog"],
    summary="List active products (paginated)",
    parameters=[
        OpenApiParameter("category", str, description="Category slug"),
        OpenApiParameter("brand", str, description="Brand slug"),
        OpenApiParameter("q", str, description="Search in name, brand name, or exact SKU"),
        OpenApiParameter("in_stock", bool, description="1/true: only products with stock"),
        OpenApiParameter("min_price", int, description="Toman, compared with final_price"),
        OpenApiParameter("max_price", int, description="Toman, compared with final_price"),
        OpenApiParameter("ordering", str, enum=list(ORDERINGS), description="Default is the admin-defined order"),
    ],
    responses={200: ProductListSerializer(many=True), 400: OpenApiResponse(description="Invalid filter value")},
)
class ProductListView(generics.ListAPIView):
    """Filters: category, brand (slugs), q, in_stock, min_price, max_price; ordering: newest, price, -price."""

    serializer_class = ProductListSerializer

    def get_queryset(self):
        params = self.request.query_params
        qs = active_products()

        if category := params.get("category"):
            qs = qs.filter(categories__slug=category)
        if brand := params.get("brand"):
            qs = qs.filter(brand__slug=brand)
        if q := params.get("q", "").strip():
            qs = qs.filter(Q(name__icontains=q) | Q(sku__iexact=q) | Q(brand__name__icontains=q))
        if params.get("in_stock") in ("1", "true", "True"):
            qs = qs.filter(stock__gt=0)
        if (low := _int_param(params, "min_price")) is not None:
            qs = qs.filter(_final_price__gte=low)
        if (high := _int_param(params, "max_price")) is not None:
            qs = qs.filter(_final_price__lte=high)

        ordering = params.get("ordering", "default")
        if ordering not in ORDERINGS:
            raise ValidationError({"ordering": f"یکی از {', '.join(ORDERINGS)}"})
        return qs.distinct().order_by(*ORDERINGS[ordering])


@extend_schema(
    tags=["catalog"],
    summary="Product detail by Persian slug",
    responses={200: ProductDetailSerializer, 404: OpenApiResponse(description="Unknown or inactive product")},
)
class ProductDetailView(generics.RetrieveAPIView):
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    def get_queryset(self):
        return active_products()
