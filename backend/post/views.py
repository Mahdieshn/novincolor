from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Post, PostCategory, Tag
from .serializers import PostCategorySerializer, PostDetailSerializer, PostListSerializer, TagSerializer


def public_posts():
    return Post.objects.published().select_related("category", "author").prefetch_related("tags")


def _published_count(relation):
    """Count only posts the public can see (published and already due)."""
    return Count(
        relation,
        filter=Q(**{f"{relation}__status": Post.Status.PUBLISHED, f"{relation}__published_at__lte": timezone.now()}),
        distinct=True,
    )


@extend_schema(tags=["blog"], summary="List blog categories (not paginated)")
class PostCategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PostCategorySerializer
    pagination_class = None

    def get_queryset(self):
        return PostCategory.objects.annotate(post_count=_published_count("posts"))


@extend_schema(tags=["blog"], summary="List blog tags (not paginated)")
class TagListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TagSerializer
    pagination_class = None

    def get_queryset(self):
        return Tag.objects.annotate(post_count=_published_count("posts"))


@extend_schema(
    tags=["blog"],
    summary="List published posts (paginated, newest first)",
    parameters=[
        OpenApiParameter("q", str, description="Search in title and excerpt"),
        OpenApiParameter("category", str, description="Category slug"),
        OpenApiParameter("tag", str, description="Tag slug"),
    ],
    responses={200: PostListSerializer(many=True)},
)
class PostListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PostListSerializer

    def get_queryset(self):
        params = self.request.query_params
        qs = public_posts()
        if q := params.get("q", "").strip():
            qs = qs.filter(Q(title__icontains=q) | Q(excerpt__icontains=q))
        if category := params.get("category", "").strip():
            qs = qs.filter(category__slug=category)
        if tag := params.get("tag", "").strip():
            qs = qs.filter(tags__slug=tag)
        return qs.distinct().order_by("-published_at", "-id")


@extend_schema(
    tags=["blog"],
    summary="Post detail by Persian slug",
    description="`content` is HTML, already cleaned on the server (safe to render as HTML).",
    responses={200: PostDetailSerializer, 404: OpenApiResponse(description="Unknown, draft or not yet published")},
)
class PostDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = PostDetailSerializer
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    def get_queryset(self):
        return public_posts()
