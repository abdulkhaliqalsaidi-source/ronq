from rest_framework import serializers
from .models import PaymentMethod


class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = [
            "id",
            "name",
            "type",
            "account_number",
            "instructions",
            "sort_order",
            "allowed_countries",
            "blocked_countries",
        ]
