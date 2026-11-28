from decimal import Decimal

from rest_framework import serializers

from affiliate.selectors import get_offer_summaries
from affiliate.services import _generate_unique_slug, safe_image_url
from catalog.models import Brand, Category, Product, ProductImage, ProductVariant
from catalog.serializers import resolve_asset_or_media_url
from core.models import (
    AdminAuditLog,
    FAQItem,
    HeroBanner,
    NewsletterSubscriber,
    PromoBanner,
    StaticPage,
    StoreSettings,
)
from customers.models import Customer
from notifications.models import NotificationLog, NotificationTemplate
from reviews.models import ProductReview


class AdminLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, required=True)
    password = serializers.CharField(write_only=True, required=True)


class AdminAuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default="System")

    class Meta:
        model = AdminAuditLog
        fields = [
            "id",
            "username",
            "action",
            "resource_type",
            "resource_id",
            "details",
            "ip_address",
            "created_at",
        ]
        read_only_fields = fields


class AdminStoreSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreSettings
        fields = [
            "store_name",
            "tagline",
            "logo",
            "favicon",
            "primary_color",
            "secondary_color",
            "accent_color",
            "whatsapp_number",
            "currency",
            "usd_rate",
            "operating_country",
        ]


class AdminHeroBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = HeroBanner
        fields = [
            "id",
            "title",
            "subtitle",
            "image_desktop",
            "image_mobile",
            "link_url",
            "badge_text",
            "sort_order",
            "is_active",
            "starts_at",
            "ends_at",
        ]


class AdminPromoBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoBanner
        fields = [
            "id",
            "title",
            "image",
            "link_url",
            "position",
            "sort_order",
            "is_active",
        ]


class AdminStaticPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaticPage
        fields = [
            "id",
            "title",
            "title_en",
            "slug",
            "page_type",
            "content",
            "content_en",
            "meta_title",
            "meta_description",
            "canonical_url",
            "robots_directive",
            "focus_keyword",
            "is_published",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class AdminFAQItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQItem
        fields = [
            "id",
            "question",
            "question_en",
            "answer",
            "answer_en",
            "category",
            "sort_order",
            "is_active",
        ]


class AdminCategorySerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True, default=None)
    slug = serializers.SlugField(required=False, allow_blank=True, max_length=140)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "parent",
            "parent_name",
            "image",
            "image_alt",
            "icon",
            "icon_name",
            "description",
            "seo_title",
            "seo_description",
            "canonical_url",
            "robots_directive",
            "focus_keyword",
            "is_active",
            "is_featured",
            "sort_order",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        data["image"] = resolve_asset_or_media_url(instance.image, request)
        data["icon"] = resolve_asset_or_media_url(instance.icon, request)
        return data


class AdminBrandSerializer(serializers.ModelSerializer):
    slug = serializers.SlugField(required=False, allow_blank=True, max_length=140)

    class Meta:
        model = Brand
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "logo",
            "banner",
            "description",
            "seo_title",
            "seo_description",
            "canonical_url",
            "robots_directive",
            "is_featured",
            "is_active",
            "sort_order",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        data["logo"] = resolve_asset_or_media_url(instance.logo, request)
        data["banner"] = resolve_asset_or_media_url(instance.banner, request)
        return data


class AdminProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "product", "image", "alt_text", "sort_order"]


class AdminProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "product",
            "title",
            "sku",
            "barcode",
            "condition",
            "is_active",
        ]


class AdminProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    brand_name = serializers.CharField(source="brand.name", read_only=True, default=None)
    slug = serializers.SlugField(required=False, allow_blank=True, max_length=240)
    images = AdminProductImageSerializer(many=True, read_only=True)
    variants = AdminProductVariantSerializer(many=True, read_only=True)
    primary_image = serializers.SerializerMethodField()
    primary_image_url = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=500)
    affiliate_summary = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "sku",
            "barcode",
            "item_type",
            "category",
            "category_name",
            "brand",
            "brand_name",
            "tax_class",
            "is_active",
            "is_featured",
            "is_best_seller",
            "description",
            "seo_title",
            "seo_description",
            "canonical_url",
            "robots_directive",
            "focus_keyword",
            "primary_image_alt",
            "affiliate_content",
            "attributes",
            "primary_image",
            "primary_image_url",
            "affiliate_summary",
            "images",
            "variants",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "primary_image", "affiliate_summary", "images", "variants", "created_at", "updated_at"]

    def validate_primary_image_url(self, value: str) -> str:
        cleaned = (value or "").strip()
        if cleaned and not safe_image_url(cleaned):
            raise serializers.ValidationError("يجب أن يكون رابط الصورة HTTPS صالحاً أو مسار /assets/...")
        return cleaned

    def get_primary_image(self, obj: Product) -> str | None:
        request = self.context.get("request")
        first_img = obj.images.first()
        if first_img and first_img.image:
            return resolve_asset_or_media_url(first_img.image, request)
        raw_attr = (obj.attributes or {}).get("_primary_image", "")
        if isinstance(raw_attr, str) and raw_attr.startswith("https://"):
            return raw_attr
        if raw_attr:
            return resolve_asset_or_media_url(raw_attr, request)
        return None

    def get_affiliate_summary(self, obj: Product) -> dict[str, str | int | None]:
        summaries = self.context.get("offer_summaries")
        if summaries is None:
            summaries = get_offer_summaries([obj.pk])
        summary = summaries.get(obj.pk, {"offer_count": 0, "best_price_sar": None})
        best = summary.get("best_price_sar")
        return {
            "offer_count": int(summary.get("offer_count", 0)),
            "best_price_sar": f"{Decimal(str(best)):.2f}" if best is not None else None,
        }

    def create(self, validated_data):
        image_url = validated_data.pop("primary_image_url", None)
        validated_data.setdefault("price", "0.00")
        validated_data.setdefault("stock_quantity", 50)
        if not validated_data.get("slug"):
            seed = validated_data.get("name_en") or validated_data.get("name") or "product"
            validated_data["slug"] = _generate_unique_slug(Product, seed, "prod")
        if image_url:
            attrs = dict(validated_data.get("attributes") or {})
            attrs["_primary_image"] = image_url
            validated_data["attributes"] = attrs
        return super().create(validated_data)

    def update(self, instance, validated_data):
        image_url = validated_data.pop("primary_image_url", None)
        if image_url is not None:
            attrs = dict(validated_data.get("attributes") or instance.attributes or {})
            if image_url:
                attrs["_primary_image"] = image_url
            else:
                attrs.pop("_primary_image", None)
            validated_data["attributes"] = attrs
        return super().update(instance, validated_data)


class AdminCustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "phone", "created_at"]
        read_only_fields = fields


class AdminProductReviewSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = ProductReview
        fields = [
            "id",
            "product",
            "product_name",
            "reviewer_name",
            "rating",
            "title",
            "comment",
            "is_verified_purchase",
            "is_approved",
            "created_at",
        ]
        read_only_fields = ["id", "product", "product_name", "reviewer_name", "rating", "title", "comment", "is_verified_purchase", "created_at"]


class AdminNewsletterSubscriberSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ["id", "email", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class AdminNotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = ["id", "code", "name", "channel", "subject_template", "body_template", "is_active", "updated_at"]
        read_only_fields = ["id", "updated_at"]


class AdminNotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ["id", "recipient", "channel", "subject", "status", "error_message", "created_at", "sent_at"]
        read_only_fields = fields
