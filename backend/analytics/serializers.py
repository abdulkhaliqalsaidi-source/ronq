from rest_framework import serializers


class ExecutiveKpiSerializer(serializers.Serializer):
    gross_revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    net_subtotal = serializers.DecimalField(max_digits=14, decimal_places=2)
    vat_collected = serializers.DecimalField(max_digits=14, decimal_places=2)
    total_discounts_given = serializers.DecimalField(max_digits=14, decimal_places=2)
    average_order_value = serializers.DecimalField(max_digits=14, decimal_places=2)
    total_orders = serializers.IntegerField()
    completed_orders = serializers.IntegerField()
    cancelled_orders = serializers.IntegerField()
    cancellation_rate_percentage = serializers.FloatField()


class FulfillmentStatsSerializer(serializers.Serializer):
    orders_count = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2)


class FulfillmentBreakdownSerializer(serializers.Serializer):
    home_delivery = FulfillmentStatsSerializer()
    click_and_collect = FulfillmentStatsSerializer()


class TopProductSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    product_name = serializers.CharField()
    total_quantity = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=14, decimal_places=2)


class CitySalesSerializer(serializers.Serializer):
    city = serializers.CharField()
    orders_count = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2)


class ExecutiveOverviewResponseSerializer(serializers.Serializer):
    kpis = ExecutiveKpiSerializer()
    fulfillment_breakdown = FulfillmentBreakdownSerializer()
    top_selling_products = serializers.ListField(child=TopProductSerializer())
    sales_by_city = serializers.ListField(child=CitySalesSerializer())


class VatReportFilterSerializer(serializers.Serializer):
    start_date = serializers.DateTimeField(required=False, allow_null=True)
    end_date = serializers.DateTimeField(required=False, allow_null=True)


class LowStockFilterSerializer(serializers.Serializer):
    threshold = serializers.IntegerField(default=10, min_value=1, max_value=1000)
