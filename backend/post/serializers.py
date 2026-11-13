from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Post, PostCategory, Tag

DEFAULT_AUTHOR = "نوین کالر"


class PostCategorySerializer(serializers.ModelSerializer):
    post_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = PostCategory
        fields = ["id", "name", "slug", "post_count", "seo_title", "seo_description"]


class TagSerializer(serializers.ModelSerializer):
    post_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tag
        fields = ["id", "name", "slug", "post_count"]


class CategoryRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostCategory
        fields = ["id", "name", "slug"]


class TagRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]


class PostListSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()
    category = CategoryRefSerializer(read_only=True, allow_null=True)
    tags = TagRefSerializer(many=True, read_only=True)
    author = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ["id", "title", "slug", "excerpt", "cover", "category", "tags", "author", "published_at"]

    @extend_schema_field(
        {"type": "object", "nullable": True, "properties": {"url": {"type": "string"}, "alt": {"type": "string"}}}
    )
    def get_cover(self, obj):
        return {"url": obj.cover.url, "alt": obj.cover_alt} if obj.cover else None

    @extend_schema_field(serializers.CharField())
    def get_author(self, obj):
        """Only the public name. Never the phone number the account is identified by."""
        return (obj.author.full_name if obj.author else "") or DEFAULT_AUTHOR


class PostDetailSerializer(PostListSerializer):
    seo_title = serializers.SerializerMethodField()
    seo_description = serializers.SerializerMethodField()

    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ["content", "seo_title", "seo_description", "updated_at"]

    @extend_schema_field(serializers.CharField())
    def get_seo_title(self, obj):
        return obj.seo_title or obj.title

    @extend_schema_field(serializers.CharField())
    def get_seo_description(self, obj):
        return obj.seo_description or obj.excerpt
