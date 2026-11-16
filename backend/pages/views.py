from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ContactInfo, StaticPage
from .serializers import ContactInfoSerializer, StaticPageSerializer
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from .homepage import HomePage, HomeSection, HomeItem
from .home_serializers import HomePageSerializer, HomeSectionSerializer


@extend_schema(
    tags=["pages"],
    summary="Text of a static page (about, contact, faq, terms, privacy)",
    description="Edited by staff in the admin panel. In `faq` each section is one question (`heading`) and its answer (`paragraphs`).",
    responses={200: StaticPageSerializer, 404: OpenApiResponse(description="Unknown page")},
)
class StaticPageView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = StaticPageSerializer
    queryset = StaticPage.objects.all()
    lookup_field = "slug"


@extend_schema(tags=["pages"], summary="Shop contact details (contact page and footer)", responses={200: ContactInfoSerializer})
class ContactInfoView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(ContactInfoSerializer(ContactInfo.load()).data)


@extend_schema(tags=['pages'], summary='Editable homepage content and campaign images', responses={200: HomePageSerializer})
class HomePageView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        page = get_object_or_404(HomePage, pk=1)
        sections = HomeSection.objects.filter(is_active=True).prefetch_related(
            Prefetch('items', queryset=HomeItem.objects.filter(is_active=True).prefetch_related('steps'))
        )
        # Relative media URLs keep SSR and browser requests on the storefront origin.
        return Response({
            'seo_title': page.seo_title,
            'seo_description': page.seo_description,
            'sections': HomeSectionSerializer(sections, many=True).data,
        })
