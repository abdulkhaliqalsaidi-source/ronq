from django.contrib import admin

from .models import (
    BlogArticle,
    CoreWebVitalsRecord,
    SearchConsoleMetric,
    SearchConsoleQueryMetric,
    SeoAlert,
    SeoNotification,
    SeoOverviewSnapshot,
    SeoPageAuditResult,
    SeoRecommendation,
    SeoScanRun,
    SeoSettings,
    UrlInspectionRecord,
)


@admin.register(SeoSettings)
class SeoSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not SeoSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BlogArticle)
class BlogArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "category", "is_published", "published_at", "updated_at")
    list_filter = ("is_published", "category")
    search_fields = ("title", "title_en", "slug", "focus_keyword")


@admin.register(SeoScanRun)
class SeoScanRunAdmin(admin.ModelAdmin):
    list_display = ("id", "trigger_type", "status", "pages_scanned", "issues_found", "score", "started_at")
    list_filter = ("trigger_type", "status")


@admin.register(SeoPageAuditResult)
class SeoPageAuditResultAdmin(admin.ModelAdmin):
    list_display = ("url_path", "page_type", "http_status", "is_indexable", "seo_score", "audited_at")
    list_filter = ("page_type", "is_indexable", "http_status")
    search_fields = ("url_path", "title")


@admin.register(SeoAlert)
class SeoAlertAdmin(admin.ModelAdmin):
    list_display = ("title", "severity", "status", "page_type", "affected_url", "detected_at")
    list_filter = ("severity", "status", "page_type", "issue_type")
    search_fields = ("title", "affected_url", "rule_code")


@admin.register(SeoNotification)
class SeoNotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "notification_type", "severity", "is_read", "created_at")
    list_filter = ("is_read", "severity", "notification_type")


@admin.register(SeoRecommendation)
class SeoRecommendationAdmin(admin.ModelAdmin):
    list_display = ("recommendation_type", "priority", "status", "affected_url", "created_at")
    list_filter = ("priority", "status", "target_type")


admin.site.register(SeoOverviewSnapshot)
admin.site.register(SearchConsoleMetric)
admin.site.register(SearchConsoleQueryMetric)
admin.site.register(UrlInspectionRecord)
admin.site.register(CoreWebVitalsRecord)
