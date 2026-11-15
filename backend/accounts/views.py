from django.conf import settings
from django.contrib.auth import login, logout
from django.middleware.csrf import get_token
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .channels import available_channels
from .models import Address, User
from .otp import InvalidOTP, OTPError, OTPThrottled, request_otp, verify_otp
from .serializers import (
    AddressSerializer,
    ProfileSerializer,
    RequestOTPSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)


def client_ip(request):
    if settings.USE_X_FORWARDED_FOR:
        # Nginx appends the address it saw as the last entry; earlier ones are client-supplied.
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR")


def error_response(exc: OTPError):
    if isinstance(exc, OTPThrottled):
        return Response(
            {"detail": exc.message, "retry_after": exc.retry_after},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(exc.retry_after)},
        )
    return Response({"detail": exc.message}, status=status.HTTP_400_BAD_REQUEST)


ERR = inline_serializer("Error", {"detail": drf_serializers.CharField()})
THROTTLED = inline_serializer(
    "Throttled", {"detail": drf_serializers.CharField(), "retry_after": drf_serializers.IntegerField()}
)


@extend_schema(
    tags=["auth"],
    summary="Set the CSRF cookie",
    responses=inline_serializer("CsrfResponse", {"channels": drf_serializers.ListField(child=drf_serializers.CharField())}),
)
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    """Sets the csrftoken cookie; call once before the first POST."""
    get_token(request._request)
    return Response({"channels": available_channels()})


@extend_schema(
    tags=["auth"],
    summary="Send a login code",
    request=RequestOTPSerializer,
    responses={
        200: inline_serializer("OtpRequested", {"cooldown": drf_serializers.IntegerField()}),
        400: OpenApiResponse(description="Invalid phone/channel or delivery failed"),
        429: OpenApiResponse(THROTTLED, description="Too many requests; see retry_after"),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def otp_request(request):
    serializer = RequestOTPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        cooldown = request_otp(
            serializer.validated_data["phone"],
            serializer.validated_data.get("channel"),
            client_ip(request),
        )
    except OTPError as exc:
        return error_response(exc)
    # Same answer whether or not the number already has an account.
    return Response({"cooldown": cooldown})


@extend_schema(
    tags=["auth"],
    summary="Verify the code and sign in (creates the account if new)",
    request=VerifyOTPSerializer,
    responses={
        200: inline_serializer("OtpVerified", {"user": UserSerializer(), "created": drf_serializers.BooleanField()}),
        400: OpenApiResponse(ERR, description="Wrong, expired or exhausted code"),
        403: OpenApiResponse(ERR, description="Account disabled, or CSRF failure"),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def otp_verify(request):
    serializer = VerifyOTPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    phone = serializer.validated_data["phone"]
    try:
        verify_otp(phone, serializer.validated_data["code"])
    except InvalidOTP as exc:
        return error_response(exc)

    # The number is proven: log in, creating the account (or adopting a guest-created one).
    user, created = User.objects.get_or_create(phone=phone, defaults={"phone_verified": True})
    if not user.is_active:
        return Response({"detail": "این حساب غیرفعال است."}, status=status.HTTP_403_FORBIDDEN)
    if not user.phone_verified:
        user.phone_verified = True
        user.save(update_fields=["phone_verified"])
    login(request._request, user)
    return Response({"user": UserSerializer(user).data, "created": created})


@extend_schema(tags=["auth"], summary="Sign out", request=None, responses={204: None, 401: OpenApiResponse(ERR)})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request._request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    tags=["auth"],
    methods=["GET"],
    summary="Current user",
    responses={200: UserSerializer, 401: OpenApiResponse(ERR, description="Not signed in")},
)
@extend_schema(
    tags=["auth"],
    methods=["PATCH"],
    summary="Update name or email",
    request=ProfileSerializer,
    responses={200: UserSerializer, 400: OpenApiResponse(description="Field errors"), 401: OpenApiResponse(ERR)},
)
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    if request.method == "PATCH":
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(UserSerializer(request.user).data)


@extend_schema_view(
    get=extend_schema(tags=["addresses"], summary="My saved addresses (newest first)"),
    post=extend_schema(
        tags=["addresses"],
        summary="Save a new address",
        responses={201: AddressSerializer, 400: OpenApiResponse(description="Field errors, or the limit of 10 addresses")},
    ),
)
class AddressListView(generics.ListCreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user).select_related("province", "city")

    def perform_create(self, serializer):
        if self.get_queryset().count() >= Address.MAX_PER_USER:
            raise ValidationError({"detail": f"حداکثر {Address.MAX_PER_USER} نشانی می‌توانید ذخیره کنید."})
        serializer.save(user=self.request.user)


@extend_schema_view(
    get=extend_schema(tags=["addresses"], summary="One saved address"),
    patch=extend_schema(tags=["addresses"], summary="Edit a saved address"),
    put=extend_schema(exclude=True),
    delete=extend_schema(tags=["addresses"], summary="Delete a saved address"),
)
class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        # Other people's addresses are simply not found.
        return Address.objects.filter(user=self.request.user).select_related("province", "city")
