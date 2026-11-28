from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import PdplDataErasureView, PdplDataExportView

urlpatterns = []
urlpatterns += [
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("customer/data-export/", PdplDataExportView.as_view(), name="customer-pdpl-export"),
    path("customer/data-erasure/", PdplDataErasureView.as_view(), name="customer-pdpl-erasure"),
]
