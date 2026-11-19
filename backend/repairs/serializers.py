from rest_framework import serializers
from .models import RepairTicket


class CreateRepairTicketSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=120)
    customer_phone = serializers.CharField(max_length=20)
    device_name = serializers.CharField(max_length=150)
    serial_imei = serializers.CharField(max_length=64)
    fault_description = serializers.CharField(min_length=5)
    branch_id = serializers.IntegerField(required=False, allow_null=True)
    is_covered_under_warranty = serializers.BooleanField(default=True)


class RepairTicketSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = RepairTicket
        fields = [
            "ticket_number", "customer_name", "customer_phone", "device_name",
            "serial_imei", "fault_description", "status", "status_display",
            "branch_name", "is_covered_under_warranty", "repair_cost",
            "technician_notes", "created_at",
        ]
