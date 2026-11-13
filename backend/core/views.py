from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Province
from .serializers import ProvinceSerializer


@extend_schema(tags=["core"], summary="Liveness check", responses={200: None})
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


@extend_schema(tags=["core"], summary="Provinces with their cities", responses={200: ProvinceSerializer(many=True)})
@api_view(["GET"])
@permission_classes([AllowAny])
def provinces(request):
    """Every province with its cities, for the checkout address selects (about 1000 rows in total)."""
    return Response(ProvinceSerializer(Province.objects.prefetch_related("cities"), many=True).data)
