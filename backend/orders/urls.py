from django.urls import path
from .views import (
    CreateOrderView,
    OrderConfirmPickupView,
    OrderInvoiceDetailView,
    OrderInvoicePdfView,
    OrderScanSerialView,
    PaymentProofUploadView,
    TrackOrderView,
)

urlpatterns = [
    path("orders/", CreateOrderView.as_view(), name="order-create"),
    path("orders/track/", TrackOrderView.as_view(), name="order-track"),
    path("orders/<str:number>/payment-proof/", PaymentProofUploadView.as_view(), name="payment-proof-upload"),
    path("orders/<str:number>/invoice/", OrderInvoiceDetailView.as_view(), name="order-invoice-detail"),
    path("orders/<str:number>/invoice/pdf/", OrderInvoicePdfView.as_view(), name="order-invoice-pdf"),
    path("orders/<str:number>/confirm-pickup/", OrderConfirmPickupView.as_view(), name="order-confirm-pickup"),
    path("orders/<str:number>/scan-serial/", OrderScanSerialView.as_view(), name="order-scan-serial"),
]
