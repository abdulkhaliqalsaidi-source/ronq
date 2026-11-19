from django.urls import path
from .views import (
    CustomerAccountView,
    CustomerLogoutView,
    CustomerOrdersView,
    PdplDataErasureView,
    PdplDataExportView,
    PhoneCodeRequestView,
    PhoneCodeVerifyView,
)

urlpatterns = [
    path("auth/phone/request-code/", PhoneCodeRequestView.as_view(), name="phone-code-request"),
    path("auth/phone/verify-code/", PhoneCodeVerifyView.as_view(), name="phone-code-verify"),
    path("auth/me/", CustomerAccountView.as_view(), name="customer-account"),
    path("auth/logout/", CustomerLogoutView.as_view(), name="customer-logout"),
    path("account/orders/", CustomerOrdersView.as_view(), name="customer-orders"),
    path("customer/data-export/", PdplDataExportView.as_view(), name="customer-pdpl-export"),
    path("customer/data-erasure/", PdplDataErasureView.as_view(), name="customer-pdpl-erasure"),
]
