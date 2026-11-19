from rest_framework import serializers
from .models import Zone, YemenDeliveryZone


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = ["id", "name", "country_code", "delivery_fee", "sort_order"]


class YemenDeliveryZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = YemenDeliveryZone
        fields = [
            "id",
            "city_ar",
            "city_en",
            "zone_code",
            "fee_sar",
            "min_days",
            "max_days",
            "carrier",
            "is_active",
        ]
