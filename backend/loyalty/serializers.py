from rest_framework import serializers
from .models import JarirDiscountCard


class JarirDiscountCardSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)

    class Meta:
        model = JarirDiscountCard
        fields = [
            "card_number", "barcode", "points_balance", "discount_rate_books",
            "is_active", "issued_at", "expires_at", "customer_name", "customer_phone",
        ]
