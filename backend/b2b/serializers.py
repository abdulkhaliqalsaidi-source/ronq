from rest_framework import serializers
from .models import B2BQuoteRequest, CorporateClient


class SubmitB2BRFQSerializer(serializers.Serializer):
    company_name = serializers.CharField(max_length=200)
    cr_number = serializers.CharField(max_length=30)
    vat_number = serializers.CharField(max_length=30)
    contact_name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    city = serializers.CharField(max_length=100)
    project_title = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    requested_items = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
    )


class B2BQuoteRequestSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="client.company_name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = B2BQuoteRequest
        fields = [
            "rfq_number", "company_name", "project_title", "requested_items",
            "total_quoted_amount", "status", "status_display", "created_at",
        ]
