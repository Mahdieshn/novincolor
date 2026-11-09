from django.conf import settings
from django.contrib.auth import login, logout
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .channels import available_channels
from .models import User
from .otp import InvalidOTP, OTPError, OTPThrottled, request_otp, verify_otp
from .serializers import (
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


@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    """Sets the csrftoken cookie; call once before the first POST."""
    get_token(request._request)
    return Response({"channels": available_channels()})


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


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request._request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    if request.method == "PATCH":
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(UserSerializer(request.user).data)
