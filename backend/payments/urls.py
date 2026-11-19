from django.urls import path
from .views import (
    CheckoutInitiatePaymentView,
    PaymentMethodListView,
    PaymentWebhookView,
    ProtectedReceiptView,
)

urlpatterns = [
    path("payment-methods/", PaymentMethodListView.as_view(), name="payment-method-list"),
    path("payments/checkout/", CheckoutInitiatePaymentView.as_view(), name="payments-checkout-initiate"),
    path("payments/webhook/<str:gateway>/", PaymentWebhookView.as_view(), name="payments-webhook"),
    path("payments/receipts/<int:proof_id>/", ProtectedReceiptView.as_view(), name="protected-receipt"),
]
