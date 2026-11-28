from django.urls import path
from core.routers import ExtendedDefaultRouter
from .views import (
    AffiliateAnalyticsView,
    AffiliateQuickProductView,
    AffiliateStoreAdminViewSet,
    ClickLogAdminViewSet,
    FeedSourceAdminViewSet,
    FeedSyncRunAdminViewSet,
    FeedTemplateDownloadView,
    ProductOfferAdminViewSet,
)

router = ExtendedDefaultRouter(
    root_view_name="affiliate-admin-root",
    extra_routes=[
        ("analytics", "affiliate-analytics"),
        ("quick-product", "affiliate-quick-product"),
        ("feed-template", "affiliate-feed-template"),
    ],
)
router.register("stores", AffiliateStoreAdminViewSet, basename="affiliate-store")
router.register("offers", ProductOfferAdminViewSet, basename="affiliate-offer")
router.register("clicks", ClickLogAdminViewSet, basename="affiliate-click")
router.register("feeds", FeedSourceAdminViewSet, basename="affiliate-feed")
router.register("sync-runs", FeedSyncRunAdminViewSet, basename="affiliate-sync-run")

urlpatterns = router.urls + [
    path("analytics/", AffiliateAnalyticsView.as_view(), name="affiliate-analytics"),
    path("quick-product/", AffiliateQuickProductView.as_view(), name="affiliate-quick-product"),
    path("feed-template/", FeedTemplateDownloadView.as_view(), name="affiliate-feed-template"),
]
