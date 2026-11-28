from django.urls import path
from .views import ProtectedReceiptView

urlpatterns = [
    path("payments/receipts/<int:proof_id>/", ProtectedReceiptView.as_view(), name="protected-receipt"),
]
