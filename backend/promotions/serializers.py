from decimal import Decimal
from rest_framework import serializers
from .models import BankBinPromotion, Coupon, GiftCard


class CouponPreviewSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))


class BankBinPromotionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankBinPromotion
        fields = [
            "id", "name", "bank_name", "discount_percentage",
            "max_discount", "min_spend", "is_active",
        ]


class GiftCardBalanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = GiftCard
        fields = ["code", "current_balance", "expires_at", "is_active"]
