"""Read-only access to historical payment receipts for authorized staff."""
import mimetypes
import os

from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAdminUser
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import PaymentProof


class ProtectedReceiptView(APIView):
    """Serve an archived receipt to authenticated staff only."""
    authentication_classes = [JWTAuthentication, TokenAuthentication]
    permission_classes = [IsAdminUser]

    def get(self, request, proof_id: int):
        try:
            proof = PaymentProof.objects.get(pk=proof_id)
        except PaymentProof.DoesNotExist:
            raise Http404("إثبات الدفع غير موجود")

        if not proof.receipt_image:
            raise Http404("لا توجد صورة لهذا الإثبات")

        content_type = mimetypes.guess_type(proof.receipt_image.name)[0] or "image/webp"
        try:
            file_handle = proof.receipt_image.open("rb")
            response = FileResponse(file_handle, content_type=content_type)
            response["X-Content-Type-Options"] = "nosniff"
            return response
        except (FileNotFoundError, ValueError):
            legacy_path = os.path.join(str(settings.MEDIA_ROOT), proof.receipt_image.name)
            if os.path.isfile(legacy_path):
                response = FileResponse(open(legacy_path, "rb"), content_type=content_type)
                response["X-Content-Type-Options"] = "nosniff"
                return response
            raise Http404("ملف الصورة غير موجود على الخادم")
