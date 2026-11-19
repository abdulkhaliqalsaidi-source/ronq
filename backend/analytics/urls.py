from django.urls import path
from .views import (
    ExecutiveOverviewView,
    ZatcaVatReportView,
    LowStockReportView,
)

app_name = "analytics"

urlpatterns = [
    path("analytics/overview/", ExecutiveOverviewView.as_view(), name="overview"),
    path("analytics/vat-report/", ZatcaVatReportView.as_view(), name="vat-report"),
    path("analytics/low-stock/", LowStockReportView.as_view(), name="low-stock"),
]
