from django.contrib.contenttypes.models import ContentType
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from catalog.views import active_products
from post.views import public_posts

from .models import Comment
from .serializers import CommentCreateSerializer, CommentSerializer


class CommentWriteThrottle(SimpleRateThrottle):
    """Limits posting only (GET is free), per signed-in user."""

    scope = "comment"

    def get_cache_key(self, request, view):
        if request.method != "POST" or not request.user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class CommentListCreateView(generics.ListCreateAPIView):
    """Shared by every commentable model: subclasses only say which items are public."""

    permission_classes = [IsAuthenticatedOrReadOnly]
    throttle_classes = [CommentWriteThrottle]

    def target_queryset(self):
        raise NotImplementedError

    def get_target(self):
        return get_object_or_404(self.target_queryset(), slug=self.kwargs["slug"])

    def get_queryset(self):
        target = self.get_target()
        replies = Comment.objects.approved().select_related("user").order_by("created_at", "id")
        return (
            Comment.objects.approved()
            .for_object(target)
            .filter(parent__isnull=True)
            .select_related("user")
            .prefetch_related(Prefetch("replies", queryset=replies, to_attr="approved_replies"))
        )

    def get_serializer_class(self):
        return CommentCreateSerializer if self.request.method == "POST" else CommentSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if self.request.method == "POST":
            context["target"] = self.get_target()
            context["content_type"] = ContentType.objects.get_for_model(context["target"])
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target = serializer.context["target"]
        # status is never taken from the client: new comments wait for a moderator.
        serializer.save(user=request.user, content_object=target, status=Comment.Status.PENDING)
        return Response(
            {"detail": "نظر شما ثبت شد و پس از تأیید نمایش داده می‌شود."}, status=status.HTTP_201_CREATED
        )


_RESPONSES = {
    201: OpenApiResponse(description="Saved, waiting for moderation"),
    400: OpenApiResponse(description="Field errors"),
    401: OpenApiResponse(description="Not signed in"),
    404: OpenApiResponse(description="Unknown or hidden item"),
    429: OpenApiResponse(description="Too many comments"),
}


@extend_schema_view(
    get=extend_schema(tags=["comments"], summary="Approved comments of a product (with replies)"),
    post=extend_schema(tags=["comments"], summary="Add a comment to a product (signed in)", responses=_RESPONSES),
)
class ProductCommentListCreateView(CommentListCreateView):
    def target_queryset(self):
        return active_products()


@extend_schema_view(
    get=extend_schema(tags=["comments"], summary="Approved comments of a blog post (with replies)"),
    post=extend_schema(tags=["comments"], summary="Add a comment to a blog post (signed in)", responses=_RESPONSES),
)
class PostCommentListCreateView(CommentListCreateView):
    def target_queryset(self):
        return public_posts()
