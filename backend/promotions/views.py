from django.core.exceptions import ValidationError
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BankBinPromotion
from .serializers import (
    BankBinPromotionSerializer,
    CouponPreviewSerializer,
)
from .services import (
    calculate_bank_bin_discount,
    calculate_coupon_discount,
)


class CouponPreviewView(APIView):
    """
    POST /api/v1/promotions/coupon/preview/
    Payload: {"code": "JARIR10", "subtotal": "500.00"}
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CouponPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data["code"]
        subtotal = serializer.validated_data["subtotal"]

        try:
            coupon, discount = calculate_coupon_discount(coupon_code=code, subtotal=subtotal)
            new_total = max(0, subtotal - discount)
            return Response({
                "code": coupon.code,
                "discount_type": coupon.discount_type,
                "discount_value": coupon.discount_value,
                "discount_amount": discount,
                "subtotal": subtotal,
                "new_subtotal": new_total,
                "description": coupon.description,
            }, status=status.HTTP_200_OK)
        except ValidationError as exc:
            return Response({"detail": str(exc.message if hasattr(exc, "message") else exc)}, status=status.HTTP_400_BAD_REQUEST)


class BankBinPromotionListView(generics.ListAPIView):
    """GET /api/v1/promotions/bank-promotions/ — active bank offers."""
    permission_classes = [AllowAny]
    serializer_class = BankBinPromotionSerializer
    queryset = BankBinPromotion.objects.filter(is_active=True)


class BankBinCheckView(APIView):
    """
    POST /api/v1/promotions/bank-promotions/check/
    Payload: {"bin": "458838", "subtotal": "800.00"}
    """
    permission_classes = [AllowAny]

    def post(self, request):
        card_bin = str(request.data.get("bin", ""))[:6]
        subtotal = request.data.get("subtotal", 0)
        from decimal import Decimal
        try:
            subtotal_dec = Decimal(str(subtotal))
        except Exception:
            return Response({"detail": "أدخل مبلغاً صالحاً"}, status=status.HTTP_400_BAD_REQUEST)

        promo, discount = calculate_bank_bin_discount(card_number_prefix=card_bin, subtotal=subtotal_dec)
        if not promo:
            return Response({"eligible": False, "discount_amount": 0}, status=status.HTTP_200_OK)

        return Response({
            "eligible": True,
            "promotion_name": promo.name,
            "bank_name": promo.bank_name,
            "discount_percentage": promo.discount_percentage,
            "discount_amount": discount,
            "new_subtotal": max(0, subtotal_dec - discount),
        }, status=status.HTTP_200_OK)
