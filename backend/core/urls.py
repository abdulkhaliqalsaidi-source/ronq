from django.urls import path
from .views import (
    FAQListView,
    HealthLiveView,
    HealthReadyView,
    HeroBannerListView,
    NewsletterSubscriptionView,
    PromoBannerListView,
    StaticPageDetailView,
    StoreBranchListView,
    StoreSettingsView,
    TaxClassListView,
)

urlpatterns = [
    path("health/live/", HealthLiveView.as_view(), name="health-live"),
    path("health/ready/", HealthReadyView.as_view(), name="health-ready"),
    path("store-settings/", StoreSettingsView.as_view(), name="store-settings"),
    path("newsletter/subscribe/", NewsletterSubscriptionView.as_view(), name="newsletter-subscribe"),
    path("branches/", StoreBranchListView.as_view(), name="store-branches"),
    path("banners/hero/", HeroBannerListView.as_view(), name="hero-banners"),
    path("cms/hero-banners/", HeroBannerListView.as_view(), name="cms-hero-banners"),
    path("banners/promo/", PromoBannerListView.as_view(), name="promo-banners"),
    path("cms/promo-banners/", PromoBannerListView.as_view(), name="cms-promo-banners"),
    path("pages/<slug:slug>/", StaticPageDetailView.as_view(), name="static-page-detail"),
    path("faqs/", FAQListView.as_view(), name="faqs-list"),
    path("tax-classes/", TaxClassListView.as_view(), name="tax-classes-list"),
]
