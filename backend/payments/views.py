import os
from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework import generics, permissions, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.models import Order
from .models import PaymentMethod, PaymentProof, PaymentTransaction
from .serializers import PaymentMethodSerializer
from .services import initiate_order_payment, process_payment_notification


class PaymentMethodListView(generics.ListAPIView):
    """GET /api/v1/payment-methods/ — active methods filtered by country."""
    permission_classes = [AllowAny]
    serializer_class = PaymentMethodSerializer

    def get_queryset(self):
        from .selectors import get_available_payment_methods
        country = self.request.query_params.get("country", "")
        if country:
            return get_available_payment_methods(country)
        return PaymentMethod.objects.filter(is_active=True).order_by("sort_order", "name")


class CheckoutInitiatePaymentView(APIView):
    """
    POST /api/v1/payments/checkout/
    Body: {"order_number": "JR-ABC123", "gateway": "moyasar", "return_url": "https://..."}
    """
    permission_classes = [AllowAny]

    def post(self, request):
        order_number = request.data.get("order_number")
        gateway = request.data.get("gateway", "moyasar")
        return_url = request.data.get("return_url", "/checkout/complete/")

        order = Order.objects.filter(number=order_number).first()
        if not order:
            return Response({"detail": "الطلب غير موجود"}, status=status.HTTP_404_NOT_FOUND)

        try:
            initiation = initiate_order_payment(
                order=order,
                gateway_name=gateway,
                return_url=return_url,
                extra_params=request.data.get("extra_params", {}),
            )
            return Response(initiation, status=status.HTTP_200_OK)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class PaymentWebhookView(APIView):
    """
    POST /api/v1/payments/webhook/<gateway>/
    Processes payment status updates directly from Moyasar, Tamara, Tabby.
    """
    permission_classes = [AllowAny]

    def post(self, request, gateway: str):
        payload = request.data
        transaction_id = (
            payload.get("id")
            or payload.get("order_id")
            or payload.get("payment_id")
            or payload.get("transaction_id")
        )
        if not transaction_id:
            return Response({"detail": "معرّف المعاملة مفقود في البيانات"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            tx = process_payment_notification(
                gateway_name=gateway,
                transaction_id=str(transaction_id),
                payload=payload,
            )
            return Response({"status": tx.status, "transaction_id": tx.transaction_id}, status=status.HTTP_200_OK)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class ProtectedReceiptView(APIView):
    """
    GET /api/v1/payments/receipts/<int:proof_id>/
    Protected endpoint: only authenticated staff members can view customer payment receipts.
    Prevents public scraping and IDOR attacks on financial transaction proofs.
    """
    permission_classes = [permissions.IsAdminUser]

    def get(self, request, proof_id: int):
        try:
            proof = PaymentProof.objects.get(pk=proof_id)
        except PaymentProof.DoesNotExist:
            raise Http404("إثبات الدفع غير موجود")

        if not proof.receipt_image:
            raise Http404("لا توجد صورة لهذا الإثبات")

        try:
            file_handle = proof.receipt_image.open("rb")
            response = FileResponse(file_handle, content_type="image/webp")
            response["X-Content-Type-Options"] = "nosniff"
            return response
        except (FileNotFoundError, ValueError):
            raise Http404("ملف الصورة غير موجود على الخادم")
