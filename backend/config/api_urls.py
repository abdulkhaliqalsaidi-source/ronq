"""API v1 URL routing — all public endpoints listed here."""
from django.urls import path, include

urlpatterns = [
    path("", include("core.urls")),
    path("", include("catalog.urls")),
    path("", include("delivery.urls")),
    path("", include("payments.urls")),
    path("", include("orders.urls")),
    path("", include("customers.urls")),
    path("", include("reviews.urls")),
    path("", include("promotions.urls")),
    path("", include("digital_goods.urls")),
    path("", include("returns.urls")),
    path("", include("loyalty.urls")),
    path("", include("trade_in.urls")),
    path("", include("repairs.urls")),
    path("", include("b2b.urls")),
    path("", include("analytics.urls")),
    path("admin/", include("admin_api.urls")),
]
