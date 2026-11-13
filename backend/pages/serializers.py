import re

from rest_framework import serializers

from .models import ContactInfo, PageSection, SocialLink, StaticPage, split_lines, split_paragraphs

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def tel_href(display):
    """`۰۲۱-۴۶۸۳۲۱۰۹` -> `tel:+982146832109` (Iranian numbers: the leading 0 becomes +98)."""
    digits = re.sub(r"\D", "", (display or "").translate(_DIGITS))
    if not digits:
        return ""
    return "tel:+98" + digits[1:] if digits.startswith("0") else "tel:+" + digits


class PageSectionSerializer(serializers.ModelSerializer):
    paragraphs = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()

    class Meta:
        model = PageSection
        fields = ["heading", "paragraphs", "items"]

    def get_paragraphs(self, obj) -> list[str]:
        return split_paragraphs(obj.paragraphs)

    def get_items(self, obj) -> list[str]:
        return split_lines(obj.items)


class StaticPageSerializer(serializers.ModelSerializer):
    seo_title = serializers.SerializerMethodField()
    sections = PageSectionSerializer(many=True, read_only=True)

    class Meta:
        model = StaticPage
        fields = ["slug", "title", "intro", "seo_title", "description", "sections"]

    def get_seo_title(self, obj) -> str:
        return obj.seo_title or obj.title


class PhoneSerializer(serializers.Serializer):
    display = serializers.CharField()
    href = serializers.CharField()


class SocialLinkSerializer(serializers.ModelSerializer):
    href = serializers.CharField(source="url")

    class Meta:
        model = SocialLink
        fields = ["label", "href", "handle"]


class ContactInfoSerializer(serializers.ModelSerializer):
    phone = serializers.SerializerMethodField()
    mobile = serializers.SerializerMethodField()
    social = serializers.SerializerMethodField()

    class Meta:
        model = ContactInfo
        fields = ["phone", "mobile", "email", "address", "social"]

    def get_phone(self, obj) -> PhoneSerializer:
        return {"display": obj.phone, "href": tel_href(obj.phone)}

    def get_mobile(self, obj) -> PhoneSerializer:
        return {"display": obj.mobile, "href": tel_href(obj.mobile)}

    def get_social(self, obj) -> list[SocialLinkSerializer]:
        if obj.pk is None:  # nothing saved yet
            return []
        return SocialLinkSerializer(obj.social_links.all(), many=True).data
