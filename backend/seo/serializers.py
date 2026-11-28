from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from catalog.models import Category, Product, ProductImage
from seo.models import (
    BlogArticle,
    SeoAlert,
    SeoNotification,
    SeoPageAuditResult,
    SeoRecommendation,
    SeoScanRun,
    SeoSettings,
)


class SeoSettingsSerializer(serializers.ModelSerializer):
    has_telegram_token = serializers.SerializerMethodField()
    has_gsc_credentials = serializers.SerializerMethodField()
    has_gsc_oauth = serializers.SerializerMethodField()
    has_psi_api_key = serializers.SerializerMethodField()

    class Meta:
        model = SeoSettings
        fields = [
            "public_base_url",
            "site_indexing_enabled",
            "default_title_template",
            "homepage_seo_title",
            "homepage_seo_description",
            "homepage_canonical_url",
            "homepage_robots",
            "robots_txt_content",
            "sitemap_enabled",
            "sitemap_include_products",
            "sitemap_include_categories",
            "sitemap_include_brands",
            "sitemap_include_articles",
            "sitemap_include_pages",
            "affiliate_disclosure_required",
            "affiliate_disclosure_text",
            "auto_audit_frequency",
            "audit_on_product_change",
            "audit_on_category_change",
            "audit_on_article_publish",
            "audit_rate_limit_seconds",
            "crawl_request_delay_ms",
            "max_pages_per_audit",
            "enable_playwright_csr_audit",
            "notify_dashboard",
            "notify_email_enabled",
            "notify_email_recipients",
            "notify_telegram_enabled",
            "telegram_bot_token",
            "telegram_chat_id",
            "notify_min_severity",
            "gsc_enabled",
            "gsc_site_url",
            "gsc_credentials_json",
            "gsc_oauth_client_id",
            "gsc_oauth_client_secret",
            "gsc_oauth_refresh_token",
            "gsc_last_synced_at",
            "gsc_last_error",
            "psi_enabled",
            "psi_api_key",
            "psi_last_synced_at",
            "has_telegram_token",
            "has_gsc_credentials",
            "has_gsc_oauth",
            "has_psi_api_key",
            "updated_at",
        ]
        read_only_fields = [
            "gsc_last_synced_at",
            "gsc_last_error",
            "psi_last_synced_at",
            "has_telegram_token",
            "has_gsc_credentials",
            "has_gsc_oauth",
            "has_psi_api_key",
            "updated_at",
        ]
        extra_kwargs = {
            "telegram_bot_token": {"write_only": True, "required": False, "allow_blank": True},
            "gsc_credentials_json": {"write_only": True, "required": False, "allow_blank": True},
            "gsc_oauth_client_secret": {"write_only": True, "required": False, "allow_blank": True},
            "gsc_oauth_refresh_token": {"write_only": True, "required": False, "allow_blank": True},
            "psi_api_key": {"write_only": True, "required": False, "allow_blank": True},
        }

    def get_has_telegram_token(self, obj: SeoSettings) -> bool:
        return bool((obj.telegram_bot_token or "").strip())

    def get_has_gsc_credentials(self, obj: SeoSettings) -> bool:
        return bool((obj.gsc_credentials_json or "").strip())

    def get_has_gsc_oauth(self, obj: SeoSettings) -> bool:
        return bool((obj.gsc_oauth_client_id or "").strip() and (obj.gsc_oauth_refresh_token or "").strip())

    def get_has_psi_api_key(self, obj: SeoSettings) -> bool:
        return bool((obj.psi_api_key or "").strip())


class BlogArticleSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    category_slug = serializers.CharField(source="category.slug", read_only=True, default=None)
    related_products_summary = serializers.SerializerMethodField()

    class Meta:
        model = BlogArticle
        fields = [
            "id",
            "title",
            "title_en",
            "slug",
            "excerpt",
            "content",
            "content_en",
            "featured_image",
            "featured_image_alt",
            "category",
            "category_name",
            "category_slug",
            "related_products",
            "related_products_summary",
            "author_name",
            "is_published",
            "published_at",
            "seo_title",
            "seo_description",
            "canonical_url",
            "robots_directive",
            "focus_keyword",
            "has_affiliate_disclosure",
            "faqs",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "category_name", "category_slug", "related_products_summary", "created_at", "updated_at"]

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_related_products_summary(self, obj: BlogArticle) -> list[dict[str, object]]:
        return [
            {"id": p.pk, "name": p.name, "slug": p.slug}
            for p in obj.related_products.all()
        ]


class PublicBlogArticleListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    category_slug = serializers.CharField(source="category.slug", read_only=True, default=None)

    class Meta:
        model = BlogArticle
        fields = [
            "id",
            "title",
            "title_en",
            "slug",
            "excerpt",
            "featured_image",
            "featured_image_alt",
            "category_name",
            "category_slug",
            "author_name",
            "published_at",
            "updated_at",
        ]


class SeoScanRunSerializer(serializers.ModelSerializer):
    triggered_by_username = serializers.CharField(source="triggered_by.username", read_only=True, default="System")

    class Meta:
        model = SeoScanRun
        fields = [
            "id",
            "scan_key",
            "trigger_type",
            "status",
            "celery_task_id",
            "target_scope",
            "target_url",
            "started_at",
            "finished_at",
            "pages_scanned",
            "pages_indexable",
            "issues_found",
            "critical_count",
            "high_count",
            "medium_count",
            "low_count",
            "score",
            "render_mode",
            "summary",
            "error_message",
            "triggered_by_username",
        ]
        read_only_fields = fields


class SeoPageAuditResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeoPageAuditResult
        fields = [
            "id",
            "scan_run",
            "url_path",
            "full_url",
            "page_type",
            "object_id",
            "http_status",
            "redirect_chain",
            "redirect_hops",
            "response_time_ms",
            "html_bytes",
            "render_mode",
            "title",
            "title_length",
            "meta_description",
            "meta_description_length",
            "canonical_url",
            "canonical_valid",
            "canonical_issue",
            "robots_meta",
            "x_robots_tag",
            "is_indexable",
            "h1_count",
            "h1_texts",
            "heading_hierarchy_valid",
            "heading_outline",
            "word_count",
            "is_thin_content",
            "is_duplicate_content",
            "images_total",
            "images_missing_alt",
            "large_images_count",
            "internal_links_count",
            "broken_links_count",
            "broken_links",
            "affiliate_links_count",
            "affiliate_links_missing_sponsored",
            "has_affiliate_disclosure",
            "has_breadcrumbs",
            "structured_data_valid",
            "structured_data_types",
            "structured_data_errors",
            "mobile_viewport_ok",
            "seo_score",
            "raw_checks",
            "audited_at",
        ]
        read_only_fields = fields


class SeoAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeoAlert
        fields = [
            "id",
            "fingerprint",
            "rule_code",
            "title",
            "issue_type",
            "severity",
            "status",
            "affected_url",
            "page_type",
            "description",
            "cause",
            "seo_impact",
            "suggested_fix",
            "affected_components",
            "evidence",
            "detected_at",
            "last_seen_at",
            "resolved_at",
            "last_scan_run",
            "resolved_by_scan",
            "resolution_note",
        ]
        read_only_fields = fields


class SeoAlertStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            SeoAlert.Status.NEW,
            SeoAlert.Status.IN_PROGRESS,
            SeoAlert.Status.IGNORED,
            SeoAlert.Status.NEEDS_MANUAL_REVIEW,
            SeoAlert.Status.RESOLVED,
        ]
    )
    resolution_note = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")


class SeoNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeoNotification
        fields = [
            "id",
            "alert",
            "scan_run",
            "title",
            "message",
            "notification_type",
            "severity",
            "page_type",
            "status_snapshot",
            "is_read",
            "read_at",
            "channels_dispatched",
            "created_at",
        ]
        read_only_fields = fields


class SeoRecommendationSerializer(serializers.ModelSerializer):
    reviewed_by_username = serializers.CharField(source="reviewed_by.username", read_only=True, default=None)

    class Meta:
        model = SeoRecommendation
        fields = [
            "id",
            "alert",
            "recommendation_type",
            "target_type",
            "target_id",
            "affected_url",
            "problem_summary",
            "recommendation_text",
            "reason",
            "priority",
            "expected_impact",
            "how_to_apply",
            "proposed_changes",
            "edited_changes",
            "status",
            "rejection_reason",
            "reviewed_by_username",
            "applied_at",
            "created_at",
        ]
        read_only_fields = fields


class ProductImageAltSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "sort_order"]


class AdminProductSeoSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    brand_name = serializers.CharField(source="brand.name", read_only=True, default=None)
    images = ProductImageAltSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "category",
            "category_name",
            "brand",
            "brand_name",
            "description",
            "seo_title",
            "seo_description",
            "canonical_url",
            "robots_directive",
            "focus_keyword",
            "primary_image_alt",
            "affiliate_content",
            "images",
            "is_active",
            "updated_at",
        ]
        read_only_fields = ["id", "name", "name_en", "slug", "category", "category_name", "brand", "brand_name", "images", "is_active", "updated_at"]


class AdminProductSeoUpdateSerializer(serializers.Serializer):
    description = serializers.CharField(required=False, allow_blank=True)
    seo_title = serializers.CharField(required=False, allow_blank=True, max_length=200)
    seo_description = serializers.CharField(required=False, allow_blank=True)
    canonical_url = serializers.URLField(required=False, allow_blank=True, max_length=500)
    robots_directive = serializers.CharField(required=False, allow_blank=True, max_length=60)
    focus_keyword = serializers.CharField(required=False, allow_blank=True, max_length=120)
    primary_image_alt = serializers.CharField(required=False, allow_blank=True, max_length=255)
    affiliate_content = serializers.JSONField(required=False)
    image_alts = serializers.ListField(child=serializers.DictField(), required=False)


class AdminCategorySeoSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True, default=None)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "parent_name",
            "description",
            "seo_title",
            "seo_description",
            "canonical_url",
            "robots_directive",
            "focus_keyword",
            "image_alt",
            "is_active",
        ]
        read_only_fields = ["id", "name", "name_en", "slug", "parent_name", "is_active"]
