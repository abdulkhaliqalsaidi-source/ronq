from django.contrib import admin
from .models import B2BQuoteRequest, CorporateClient


@admin.register(CorporateClient)
class CorporateClientAdmin(admin.ModelAdmin):
    list_display = ("company_name", "cr_number", "vat_number", "contact_name", "email", "phone", "credit_limit", "is_approved")
    list_editable = ("is_approved", "credit_limit")
    list_filter = ("is_approved",)
    search_fields = ("company_name", "cr_number", "vat_number", "email")


@admin.register(B2BQuoteRequest)
class B2BQuoteRequestAdmin(admin.ModelAdmin):
    list_display = ("rfq_number", "client", "project_title", "total_quoted_amount", "status", "created_at")
    list_editable = ("status", "total_quoted_amount")
    list_filter = ("status", "created_at")
    search_fields = ("rfq_number", "client__company_name", "project_title")
