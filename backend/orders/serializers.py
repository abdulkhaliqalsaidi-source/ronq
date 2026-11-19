"""
orders.serializers

CreateOrderSerializer: validates incoming checkout payload.
  - Does NOT accept prices from client (they're discarded/ignored).
  - Delegates to services.create_order() for all business logic.

OrderItemInputSerializer: validates each cart item (product_id + quantity only).
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from customers.models import normalize_international_phone
from .models import Order, OrderItem, OrderStatus
from .services import create_order, InsufficientStockError


class OrderItemInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=999)


class CreateOrderSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=120)
    country_code = serializers.RegexField(r"^[A-Z]{2}$", default="SA")
    phone = serializers.CharField(max_length=20)
    city = serializers.CharField(max_length=120)
    region = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    postal_code = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    zone_id = serializers.IntegerField()
    address_text = serializers.CharField(max_length=500)
    landmark = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    payment_method_id = serializers.IntegerField()
    coupon_code = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    fulfillment_type = serializers.ChoiceField(
        choices=["delivery", "pickup"], required=False, default="delivery"
    )
    pickup_branch_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    items = OrderItemInputSerializer(many=True, min_length=1)
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    location_lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True, default=None
    )
    location_lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True, default=None
    )

    def validate(self, attrs):
        try:
            attrs["phone"] = normalize_international_phone(attrs["phone"], attrs["country_code"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return attrs

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("يجب أن يحتوي الطلب على بند واحد على الأقل")
        # Check for duplicate product_ids
        seen = set()
        for item in value:
            pid = item["product_id"]
            if pid in seen:
                raise serializers.ValidationError(f"المنتج {pid} مكرر في الطلب")
            seen.add(pid)
        return value

    def create(self, validated_data):
        try:
            return create_order(**validated_data)
        except InsufficientStockError as e:
            raise serializers.ValidationError({"items": str(e)})
        except ValueError as e:
            raise serializers.ValidationError(str(e))


# ---------------------------------------------------------------------------
# Read serializers
# ---------------------------------------------------------------------------

class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product_id", "product_name", "unit_price", "quantity", "line_total"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    payment_method_name = serializers.CharField(source="payment_method.name", read_only=True)
    pickup_branch_name = serializers.CharField(source="pickup_branch.name", read_only=True, default="")

    class Meta:
        model = Order
        fields = [
            "number", "customer_name", "phone", "zone_name",
            "country_code", "city", "region", "postal_code", "currency_code",
            "address_text", "landmark", "payment_method_name",
            "fulfillment_type", "pickup_branch_name", "pickup_pin",
            "subtotal", "discount_amount", "coupon_code", "vat_amount", "delivery_fee", "total",
            "status", "status_display", "payment_status", "notes", "created_at", "items",
        ]


class TrackOrderSerializer(serializers.Serializer):
    """Input for order tracking: both number AND phone required (Spec §5 rule 8)."""
    number = serializers.CharField(max_length=20)
    phone = serializers.CharField(max_length=20)

    def validate_phone(self, value):
        try:
            return normalize_international_phone(value, country_code="SA")
        except DjangoValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
