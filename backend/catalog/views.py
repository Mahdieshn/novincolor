from django.db.models import Case, Count, IntegerField, OuterRef, Q, Subquery, Sum, When
from django.db.models.functions import Coalesce
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny

from .models import Brand, Category, Product
from .search import apply_search, normalize, resolve_query, tokenize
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
    "relevance": ["-_score", "sort_order", "-id"],  # only chosen internally when q is set
    "bestselling": ["-is_bestseller_pinned", "_pin_order", "-_sold", "sort_order", "-id"],
}

# Orders that count as a sale: paid and beyond; unpaid and cancelled orders do not.
SOLD_STATUSES = ("paid", "processing", "shipped")


def _units_sold():
    from orders.models import OrderItem

    return Subquery(
        OrderItem.objects.filter(product=OuterRef("pk"), order__status__in=SOLD_STATUSES)
        .order_by().values("product").annotate(total=Sum("quantity")).values("total")
    )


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


MAX_FILTER_VALUES = 50


def _slug_list(params, name):
    """All non-empty values of a repeatable query parameter: ?brand=a&brand=b -> ["a", "b"]."""
    return [v.strip() for v in params.getlist(name)[:MAX_FILTER_VALUES] if v.strip()]


def active_products():
    return (
        Product.objects.filter(status=Product.Status.ACTIVE)
        .select_related("brand")
        .prefetch_related("images", "categories")
        .annotate(_final_price=Coalesce("sale_price", "price"))
    )


@extend_schema(tags=["catalog"], summary="List categories (not paginated)")
class CategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(
            product_count=Count("products", filter=Q(products__status=Product.Status.ACTIVE))
        ).order_by("sort_order", "name")


@extend_schema(tags=["catalog"], summary="List brands (not paginated)")
class BrandListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = BrandSerializer
    pagination_class = None
    queryset = Brand.objects.order_by("sort_order", "name")


@extend_schema(
    tags=["catalog"],
    summary="List active products (paginated)",
    parameters=[
        OpenApiParameter(
            "category", {"type": "array", "items": {"type": "string"}}, style="form", explode=True,
            description="Category slug. Repeat to select several (?category=a&category=b): products in any of them",
        ),
        OpenApiParameter(
            "brand", {"type": "array", "items": {"type": "string"}}, style="form", explode=True,
            description="Brand slug. Repeat to select several (?brand=a&brand=b): products of any of them",
        ),
        OpenApiParameter("q", str, description="Search words (all must match) in name, brand, SKU, categories, descriptions and attributes. Persian-normalised; while q is set the default ordering is by relevance"),
        OpenApiParameter("exact", bool, description="1/true: search q exactly as typed, with no typo correction"),
        OpenApiParameter("in_stock", bool, description="1/true: only products with stock"),
        OpenApiParameter("featured", bool, description="1/true: only admin-featured products"),
        OpenApiParameter("min_price", int, description="Toman, compared with final_price"),
        OpenApiParameter("max_price", int, description="Toman, compared with final_price"),
        OpenApiParameter("ordering", str, enum=list(ORDERINGS), description="Default is the admin-defined order"),
    ],
    responses={200: ProductListSerializer(many=True), 400: OpenApiResponse(description="Invalid filter value")},
)
class ProductListView(generics.ListAPIView):
    """Filters: category, brand (slugs, repeatable), q, in_stock, min_price, max_price; ordering: newest, price, -price.

    Several values of the same filter are OR-ed (any of these brands); different filters are AND-ed.
    """

    permission_classes = [AllowAny]
    serializer_class = ProductListSerializer

    def get_queryset(self):
        params = self.request.query_params
        qs = active_products()

        if categories := _slug_list(params, "category"):
            qs = qs.filter(categories__slug__in=categories)  # the join can repeat a product: see distinct() below
        if brands := _slug_list(params, "brand"):
            qs = qs.filter(brand__slug__in=brands)
        self.search_info = None
        if q := params.get("q", "").strip():
            tokens, corrected = resolve_query(q)
            if params.get("exact") in ("1", "true", "True"):
                tokens = tokenize(q)  # still report what the correction would have been
            qs = apply_search(qs, q, tokens)
            self.search_info = {"query": q, "corrected": corrected}
        if params.get("in_stock") in ("1", "true", "True"):
            qs = qs.filter(stock__gt=0)
        if params.get("featured") in ("1", "true", "True"):
            qs = qs.filter(is_featured=True)
        if (low := _int_param(params, "min_price")) is not None:
            qs = qs.filter(_final_price__gte=low)
        if (high := _int_param(params, "max_price")) is not None:
            qs = qs.filter(_final_price__lte=high)

        ordering = params.get("ordering", "default")
        if ordering == "default" and "_score" in qs.query.annotations:
            ordering = "relevance"
        if ordering not in ORDERINGS:
            raise ValidationError({"ordering": f"یکی از {', '.join(ORDERINGS)}"})
        if ordering == "bestselling":
            # Admin-pinned products come first (by display order); then products that actually sold, best first.
            # A zero sales count is no ranking, so unpinned unsold products stay out.
            qs = qs.annotate(_sold=Coalesce(_units_sold(), 0)).filter(Q(is_bestseller_pinned=True) | Q(_sold__gt=0))
            qs = qs.annotate(_pin_order=Case(When(is_bestseller_pinned=True, then="sort_order"), default=0, output_field=IntegerField()))
        return qs.distinct().order_by(*ORDERINGS[ordering])

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        if self.search_info and isinstance(response.data, dict):  # paginated, and a search was made
            # `corrected`: the text typo correction gives (null when nothing is mistyped); searched unless ?exact=1
            response.data["search"] = self.search_info
        return response


def _name_matches(query):
    tokens = tokenize(query)
    if not tokens:
        return lambda item: False
    return lambda item: all(t in normalize(item.name) or t in normalize(item.name).replace(" ", "") for t in tokens)


@extend_schema(
    tags=["catalog"],
    summary="Search suggestions for the search box",
    parameters=[OpenApiParameter("q", str, description="What the visitor has typed so far")],
    responses={200: OpenApiResponse(description="{corrected: str | null, products: [...], categories: [...], brands: [...]}")},
)
class SearchSuggestView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if not tokenize(q):
            return Response({"corrected": None, "products": [], "categories": [], "brands": []})
        tokens, corrected = resolve_query(q)
        products = apply_search(active_products(), q, tokens).distinct().order_by("-_score", "sort_order", "-id")[:6]
        match = _name_matches(" ".join(tokens))
        return Response({
            "corrected": corrected,
            "products": ProductListSerializer(products, many=True, context={"request": request}).data,
            "categories": [{"name": c.name, "slug": c.slug} for c in Category.objects.all() if match(c)][:4],
            "brands": [{"name": b.name, "slug": b.slug} for b in Brand.objects.all() if match(b)][:4],
        })


@extend_schema(
    tags=["catalog"],
    summary="Product detail by Persian slug",
    responses={200: ProductDetailSerializer, 404: OpenApiResponse(description="Unknown or inactive product")},
)
class ProductDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    def get_queryset(self):
        return active_products()
