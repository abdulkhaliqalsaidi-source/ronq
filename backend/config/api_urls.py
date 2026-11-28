"""API v1 URL routing — all public endpoints listed here."""
from django.urls import path, include
from core.views import ApiV1RootView

urlpatterns = [
    path("", ApiV1RootView.as_view(), name="api-v1-root"),
    path("", include("core.urls")),
    path("", include("catalog.urls")),
    path("", include("customers.urls")),
    path("", include("reviews.urls")),
    path("", include("affiliate.urls")),
    path("", include("seo.urls")),
    path("admin/", include("admin_api.urls")),
]
