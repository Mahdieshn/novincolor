from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ContactInfo, StaticPage
from .serializers import ContactInfoSerializer, StaticPageSerializer


@extend_schema(
    tags=["pages"],
    summary="Text of a static page (about, contact, faq, terms, privacy)",
    description="Edited by staff in the admin panel. In `faq` each section is one question (`heading`) and its answer (`paragraphs`).",
    responses={200: StaticPageSerializer, 404: OpenApiResponse(description="Unknown page")},
)
class StaticPageView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = StaticPageSerializer
    queryset = StaticPage.objects.prefetch_related("sections")
    lookup_field = "slug"


@extend_schema(tags=["pages"], summary="Shop contact details (contact page and footer)", responses={200: ContactInfoSerializer})
class ContactInfoView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(ContactInfoSerializer(ContactInfo.load()).data)
