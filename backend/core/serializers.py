from rest_framework import serializers
from .models import (
    NewsletterSubscriber,
    StoreBranch,
    StoreSettings,
    TaxClass,
    HeroBanner,
    PromoBanner,
    StaticPage,
    FAQItem,
)


class StoreSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreSettings
        fields = [
            "store_name", "logo", "primary_color", "secondary_color",
            "whatsapp_number", "currency", "usd_rate", "return_policy",
            "enable_delivery", "enable_wallet_payment",
        ]


class NewsletterSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ["email"]

    def validate_email(self, value):
        return value.strip().lower()

    def create(self, validated_data):
        subscriber, created = NewsletterSubscriber.objects.get_or_create(
            email=validated_data["email"],
            defaults={"is_active": True},
        )
        self.send_welcome_email = created or not subscriber.is_active
        if not subscriber.is_active:
            subscriber.is_active = True
            subscriber.save(update_fields=["is_active"])
        return subscriber


class StoreBranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreBranch
        fields = ["id", "name", "city", "address", "phone", "opening_hours", "map_url", "latitude", "longitude"]


class TaxClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxClass
        fields = ["id", "name", "code", "rate", "is_default"]


def resolve_asset_or_media_url(file_field, request=None) -> str | None:
    """Helper to return absolute or relative web paths for images cleanly."""
    if not file_field:
        return None
    val = str(file_field)
    if val.startswith("/") or val.startswith("http://") or val.startswith("https://"):
        return val
    try:
        url = file_field.url
        return request.build_absolute_uri(url) if request else url
    except Exception:
        return f"/{val}" if not val.startswith("/") else val


class HeroBannerSerializer(serializers.ModelSerializer):
    image_desktop = serializers.SerializerMethodField()
    image_mobile = serializers.SerializerMethodField()

    class Meta:
        model = HeroBanner
        fields = ["id", "title", "subtitle", "image_desktop", "image_mobile", "link_url", "badge_text", "sort_order"]

    def get_image_desktop(self, obj):
        return resolve_asset_or_media_url(obj.image_desktop, self.context.get("request"))

    def get_image_mobile(self, obj):
        return resolve_asset_or_media_url(obj.image_mobile, self.context.get("request"))


class PromoBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoBanner
        fields = ["id", "title", "image", "link_url", "position", "sort_order"]


class StaticPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaticPage
        fields = ["title", "title_en", "slug", "content", "content_en", "meta_title", "meta_description", "updated_at"]


class FAQItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQItem
        fields = ["id", "question", "question_en", "answer", "answer_en", "category", "sort_order"]

