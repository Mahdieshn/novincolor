from rest_framework import serializers

from .homepage import HomeItem, HomePage, HomeSection, HomeStep


class HomeStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = HomeStep
        fields = ['id', 'title', 'description', 'link_url']


class HomeItemSerializer(serializers.ModelSerializer):
    steps = HomeStepSerializer(many=True, read_only=True)

    class Meta:
        model = HomeItem
        fields = ['id', 'title', 'accent', 'eyebrow', 'description', 'badge', 'caption', 'note',
                  'link_label', 'link_url', 'image', 'mobile_image', 'image_alt', 'icon', 'steps']


class HomeSectionSerializer(serializers.ModelSerializer):
    items = HomeItemSerializer(many=True, read_only=True)

    class Meta:
        model = HomeSection
        fields = ['key', 'eyebrow', 'title', 'description', 'link_label', 'link_url',
                  'secondary_link_label', 'secondary_link_url', 'note', 'caption', 'items']


class HomePageSerializer(serializers.ModelSerializer):
    sections = HomeSectionSerializer(many=True, read_only=True)

    class Meta:
        model = HomePage
        fields = ['seo_title', 'seo_description', 'sections']
