from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .cart import check_cart
from .serializers import CartOutSerializer, CartValidateInSerializer, serialize_cart


@extend_schema(
    tags=["cart"],
    summary="Check a cart against real prices and stock",
    description=(
        "Stateless: nothing is stored. Always 200 for a well-formed body; problems are reported per line. "
        "The server never changes quantities itself."
    ),
    request=CartValidateInSerializer,
    responses={200: CartOutSerializer, 400: OpenApiResponse(description="Malformed body")},
)
@api_view(["POST"])
def cart_validate(request):
    serializer = CartValidateInSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = check_cart(serializer.validated_data["items"])
    return Response(serialize_cart(result))
