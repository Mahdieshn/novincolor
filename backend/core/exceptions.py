from django.http import Http404
from rest_framework.exceptions import NotFound
from rest_framework.views import exception_handler


def handler(exc, context):
    """DRF's default handler, but 404 always carries a Persian message (Django's own is English)."""
    if isinstance(exc, Http404):
        exc = NotFound("یافت نشد.")
    return exception_handler(exc, context)
