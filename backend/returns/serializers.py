from rest_framework import serializers
from .models import CreditNote, ReturnItem, ReturnRequest


class ReturnItemInputSerializer(serializers.Serializer):
    order_item_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)
    reason_detail = serializers.CharField(max_length=255, required=False, allow_blank=True)


class CreateReturnRequestSerializer(serializers.Serializer):
    order_number = serializers.CharField(max_length=20)
    phone = serializers.CharField(max_length=20)
    reason = serializers.ChoiceField(choices=ReturnRequest.Reason.choices)
    refund_method = serializers.ChoiceField(
        choices=ReturnRequest.RefundMethod.choices,
        default=ReturnRequest.RefundMethod.ORIGINAL_PAYMENT,
    )
    customer_notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = ReturnItemInputSerializer(many=True, min_length=1)


class ReturnItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="order_item.product_name", read_only=True)

    class Meta:
        model = ReturnItem
        fields = ["id", "order_item_id", "product_name", "quantity", "reason_detail"]


class ReturnRequestDetailSerializer(serializers.ModelSerializer):
    items = ReturnItemSerializer(many=True, read_only=True)
    order_number = serializers.CharField(source="order.number", read_only=True)

    class Meta:
        model = ReturnRequest
        fields = [
            "number", "order_number", "reason", "status", "refund_method",
            "customer_notes", "created_at", "items",
        ]
