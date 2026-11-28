from django.urls import include, path
from core.routers import ExtendedDefaultRouter

from .views import (
    AdminAuditLogListView,
    AdminBrandViewSet,
    AdminCategoryViewSet,
    AdminCustomerViewSet,
    AdminFAQItemViewSet,
    AdminHeroBannerViewSet,
    AdminLoginView,
    AdminMeView,
    AdminNewsletterSubscriberViewSet,
    AdminNotificationLogViewSet,
    AdminNotificationTemplateViewSet,
    AdminOverviewView,
    AdminProductImageViewSet,
    AdminProductVariantViewSet,
    AdminProductViewSet,
    AdminPromoBannerViewSet,
    AdminReviewViewSet,
    AdminStaticPageViewSet,
    AdminStoreSettingsView,
)

router = ExtendedDefaultRouter(
    root_view_name="admin-api-root",
    extra_routes=[
        ("auth-login", "admin-auth-login"),
        ("auth-me", "admin-auth-me"),
        ("overview", "admin-overview"),
        ("audit-logs", "admin-audit-logs"),
        ("settings", "admin-store-settings"),
        ("affiliate", "affiliate-admin-root"),
        ("affiliate-analytics", "affiliate-analytics"),
        ("affiliate-quick-product", "affiliate-quick-product"),
        ("affiliate-feed-template", "affiliate-feed-template"),
        ("seo", "seo-admin-root"),
        ("seo-overview", "admin-seo-overview"),
        ("seo-settings", "admin-seo-settings"),
        ("seo-audit-run", "admin-seo-audit-run"),
        ("seo-products", "admin-seo-products"),
        ("seo-categories", "admin-seo-categories"),
        ("seo-sitemaps", "admin-seo-sitemaps"),
        ("seo-structured-data-validate", "admin-seo-sd-validate"),
        ("seo-search-console", "admin-seo-gsc"),
        ("seo-search-console-sync", "admin-seo-gsc-sync"),
        ("seo-search-console-inspect", "admin-seo-gsc-inspect"),
        ("seo-cwv", "admin-seo-cwv"),
    ],
)
router.register("hero-banners", AdminHeroBannerViewSet, basename="admin-hero-banners")
router.register("promo-banners", AdminPromoBannerViewSet, basename="admin-promo-banners")
router.register("pages", AdminStaticPageViewSet, basename="admin-pages")
router.register("faqs", AdminFAQItemViewSet, basename="admin-faqs")
router.register("categories", AdminCategoryViewSet, basename="admin-categories")
router.register("brands", AdminBrandViewSet, basename="admin-brands")
router.register("products", AdminProductViewSet, basename="admin-products")
router.register("product-images", AdminProductImageViewSet, basename="admin-product-images")
router.register("product-variants", AdminProductVariantViewSet, basename="admin-product-variants")
router.register("customers", AdminCustomerViewSet, basename="admin-customers")
router.register("reviews", AdminReviewViewSet, basename="admin-reviews")
router.register("subscribers", AdminNewsletterSubscriberViewSet, basename="admin-subscribers")
router.register("notification-templates", AdminNotificationTemplateViewSet, basename="admin-notification-templates")
router.register("notification-logs", AdminNotificationLogViewSet, basename="admin-notification-logs")

urlpatterns = [
    path("auth/login/", AdminLoginView.as_view(), name="admin-auth-login"),
    path("auth/me/", AdminMeView.as_view(), name="admin-auth-me"),
    path("overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
    path("settings/", AdminStoreSettingsView.as_view(), name="admin-store-settings"),
    path("affiliate/", include("affiliate.admin_urls")),
    path("seo/", include("seo.admin_urls")),
    path("", include(router.urls)),
]
