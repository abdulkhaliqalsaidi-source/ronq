from rest_framework import serializers
from .models import TradeInDeviceModel, TradeInQuote


class TradeInDeviceModelSerializer(serializers.ModelSerializer):
    brand_name = serializers.CharField(source="brand.name", read_only=True)

    class Meta:
        model = TradeInDeviceModel
        fields = ["id", "brand", "brand_name", "name", "base_value"]


class TradeInEstimateInputSerializer(serializers.Serializer):
    customer_phone = serializers.CharField(max_length=20)
    model_id = serializers.IntegerField(min_value=1)
    screen_condition = serializers.ChoiceField(choices=TradeInQuote.ScreenCondition.choices)
    body_condition = serializers.ChoiceField(choices=TradeInQuote.BodyCondition.choices)


class TradeInQuoteSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source="device_model.name", read_only=True)

    class Meta:
        model = TradeInQuote
        fields = [
            "id", "customer_phone", "device_name", "screen_condition",
            "body_condition", "estimated_voucher_value", "status", "created_at",
        ]
