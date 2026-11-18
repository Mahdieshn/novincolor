from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Comment

DEFAULT_NAME = "کاربر"


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "author", "body", "created_at", "replies"]

    @extend_schema_field(serializers.CharField())
    def get_author(self, obj):
        """Only the public name. Never the phone number the account is identified by."""
        return (obj.user.full_name if obj.user else "") or DEFAULT_NAME

    @extend_schema_field({"type": "array", "items": {"type": "object"}})
    def get_replies(self, obj):
        # Replies are prefetched (approved only) by the view; one level deep.
        return CommentReplySerializer(getattr(obj, "approved_replies", []), many=True).data


class CommentReplySerializer(CommentSerializer):
    class Meta(CommentSerializer.Meta):
        fields = ["id", "author", "body", "created_at"]


class CommentCreateSerializer(serializers.ModelSerializer):
    parent = serializers.PrimaryKeyRelatedField(
        queryset=Comment.objects.all(), required=False, allow_null=True, write_only=True
    )

    class Meta:
        model = Comment
        fields = ["body", "parent"]

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("متن نظر نمی‌تواند خالی باشد.")
        if len(value) > 2000:
            raise serializers.ValidationError("متن نظر حداکثر ۲۰۰۰ نویسه می‌تواند باشد.")
        return value

    def validate_parent(self, parent):
        target = self.context["target"]
        # Reply only to an approved top-level comment on the same item.
        if (
            parent is not None
            and (
                parent.parent_id is not None
                or parent.status != Comment.Status.APPROVED
                or parent.object_id != target.pk
                or parent.content_type_id != self.context["content_type"].pk
            )
        ):
            raise serializers.ValidationError("نظر مورد نظر برای پاسخ یافت نشد.")
        return parent
