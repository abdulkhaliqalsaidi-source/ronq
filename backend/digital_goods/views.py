from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import reveal_digital_code_for_customer


class RevealDigitalCodeView(APIView):
    """
    POST /api/v1/digital-vault/reveal/
    Decrypted on-demand delivery of gift card PIN or license key.
    Requires order_number, item_id, and matching phone number.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        order_number = request.data.get("order_number", "").strip()
        item_id = request.data.get("item_id")
        phone = request.data.get("phone", "").strip()

        if not order_number or not item_id or not phone:
            return Response(
                {"detail": "رقم الطلب ومعرف البند ورقم الجوال حقول مطلوبة"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = reveal_digital_code_for_customer(
                order_number=order_number,
                item_id=int(item_id),
                customer_phone=phone,
            )
            return Response(result, status=status.HTTP_200_OK)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
