from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminAnalyticsSummaryView,
    AdminAuditLogListView,
    AdminB2BQuoteViewSet,
    AdminBrandViewSet,
    AdminCategoryViewSet,
    AdminCouponViewSet,
    AdminCustomerViewSet,
    AdminFAQItemViewSet,
    AdminHeroBannerViewSet,
    AdminLoginView,
    AdminMeView,
    AdminNewsletterSubscriberViewSet,
    AdminNotificationLogViewSet,
    AdminNotificationTemplateViewSet,
    AdminOrderViewSet,
    AdminOverviewView,
    AdminPaymentMethodViewSet,
    AdminPaymentProofViewSet,
    AdminProductImageViewSet,
    AdminProductVariantViewSet,
    AdminProductViewSet,
    AdminPromoBannerViewSet,
    AdminRepairTicketViewSet,
    AdminReviewViewSet,
    AdminStaticPageViewSet,
    AdminStoreSettingsView,
    AdminTradeInQuoteViewSet,
    AdminZoneViewSet,
)

router = DefaultRouter()
router.register("hero-banners", AdminHeroBannerViewSet, basename="admin-hero-banners")
router.register("promo-banners", AdminPromoBannerViewSet, basename="admin-promo-banners")
router.register("pages", AdminStaticPageViewSet, basename="admin-pages")
router.register("faqs", AdminFAQItemViewSet, basename="admin-faqs")
router.register("categories", AdminCategoryViewSet, basename="admin-categories")
router.register("brands", AdminBrandViewSet, basename="admin-brands")
router.register("products", AdminProductViewSet, basename="admin-products")
router.register("product-images", AdminProductImageViewSet, basename="admin-product-images")
router.register("product-variants", AdminProductVariantViewSet, basename="admin-product-variants")
router.register("orders", AdminOrderViewSet, basename="admin-orders")
router.register("zones", AdminZoneViewSet, basename="admin-zones")
router.register("payment-methods", AdminPaymentMethodViewSet, basename="admin-payment-methods")
router.register("payment-proofs", AdminPaymentProofViewSet, basename="admin-payment-proofs")
router.register("customers", AdminCustomerViewSet, basename="admin-customers")
router.register("coupons", AdminCouponViewSet, basename="admin-coupons")
router.register("reviews", AdminReviewViewSet, basename="admin-reviews")
router.register("subscribers", AdminNewsletterSubscriberViewSet, basename="admin-subscribers")
router.register("b2b-quotes", AdminB2BQuoteViewSet, basename="admin-b2b-quotes")
router.register("tradein-quotes", AdminTradeInQuoteViewSet, basename="admin-tradein-quotes")
router.register("repair-tickets", AdminRepairTicketViewSet, basename="admin-repair-tickets")
router.register("notification-templates", AdminNotificationTemplateViewSet, basename="admin-notification-templates")
router.register("notification-logs", AdminNotificationLogViewSet, basename="admin-notification-logs")

urlpatterns = [
    path("auth/login/", AdminLoginView.as_view(), name="admin-auth-login"),
    path("auth/me/", AdminMeView.as_view(), name="admin-auth-me"),
    path("overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("analytics/summary/", AdminAnalyticsSummaryView.as_view(), name="admin-analytics-summary"),
    path("audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
    path("settings/", AdminStoreSettingsView.as_view(), name="admin-store-settings"),
    path("", include(router.urls)),
]
