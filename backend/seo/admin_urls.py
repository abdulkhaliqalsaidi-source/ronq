from django.urls import include, path
from core.routers import ExtendedDefaultRouter

from .views import (
    AdminBlogArticleViewSet,
    AdminCategorySeoDetailView,
    AdminCategorySeoListView,
    AdminCoreWebVitalsView,
    AdminProductSeoDetailView,
    AdminProductSeoListView,
    AdminSearchConsoleInspectView,
    AdminSearchConsoleSyncView,
    AdminSearchConsoleView,
    AdminSeoAlertViewSet,
    AdminSeoAuditRunView,
    AdminSeoNotificationViewSet,
    AdminSeoOverviewView,
    AdminSeoPageAuditResultViewSet,
    AdminSeoRecommendationViewSet,
    AdminSeoScanHistoryViewSet,
    AdminSeoSettingsView,
    AdminSeoSitemapStatusView,
    AdminStructuredDataValidatorView,
)

router = ExtendedDefaultRouter(
    root_view_name="seo-admin-root",
    extra_routes=[
        ("overview", "admin-seo-overview"),
        ("settings", "admin-seo-settings"),
        ("audit-run", "admin-seo-audit-run"),
        ("products", "admin-seo-products"),
        ("categories", "admin-seo-categories"),
        ("sitemaps", "admin-seo-sitemaps"),
        ("structured-data-validate", "admin-seo-sd-validate"),
        ("search-console", "admin-seo-gsc"),
        ("search-console-sync", "admin-seo-gsc-sync"),
        ("search-console-inspect", "admin-seo-gsc-inspect"),
        ("cwv", "admin-seo-cwv"),
    ],
)
router.register("scans", AdminSeoScanHistoryViewSet, basename="admin-seo-scans")
router.register("audit-results", AdminSeoPageAuditResultViewSet, basename="admin-seo-audit-results")
router.register("alerts", AdminSeoAlertViewSet, basename="admin-seo-alerts")
router.register("notifications", AdminSeoNotificationViewSet, basename="admin-seo-notifications")
router.register("recommendations", AdminSeoRecommendationViewSet, basename="admin-seo-recommendations")
router.register("articles", AdminBlogArticleViewSet, basename="admin-seo-articles")

urlpatterns = [
    path("overview/", AdminSeoOverviewView.as_view(), name="admin-seo-overview"),
    path("settings/", AdminSeoSettingsView.as_view(), name="admin-seo-settings"),
    path("audit/run/", AdminSeoAuditRunView.as_view(), name="admin-seo-audit-run"),
    path("products/", AdminProductSeoListView.as_view(), name="admin-seo-products"),
    path("products/<int:pk>/", AdminProductSeoDetailView.as_view(), name="admin-seo-product-detail"),
    path("categories/", AdminCategorySeoListView.as_view(), name="admin-seo-categories"),
    path("categories/<int:pk>/", AdminCategorySeoDetailView.as_view(), name="admin-seo-category-detail"),
    path("sitemaps/", AdminSeoSitemapStatusView.as_view(), name="admin-seo-sitemaps"),
    path("structured-data/validate/", AdminStructuredDataValidatorView.as_view(), name="admin-seo-sd-validate"),
    path("search-console/", AdminSearchConsoleView.as_view(), name="admin-seo-gsc"),
    path("search-console/sync/", AdminSearchConsoleSyncView.as_view(), name="admin-seo-gsc-sync"),
    path("search-console/inspect/", AdminSearchConsoleInspectView.as_view(), name="admin-seo-gsc-inspect"),
    path("cwv/", AdminCoreWebVitalsView.as_view(), name="admin-seo-cwv"),
    path("", include(router.urls)),
]
