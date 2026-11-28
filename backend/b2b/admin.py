from django.contrib import admin
from .models import B2BQuoteRequest, CorporateClient


@admin.register(CorporateClient)
class CorporateClientAdmin(admin.ModelAdmin):
    list_display = ("company_name", "cr_number", "vat_number", "contact_name", "email", "phone", "credit_limit", "is_approved")
    list_filter = ("is_approved",)
    search_fields = ("company_name", "cr_number", "vat_number", "email")
    readonly_fields = tuple(field.name for field in CorporateClient._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")


@admin.register(B2BQuoteRequest)
class B2BQuoteRequestAdmin(admin.ModelAdmin):
    list_display = ("rfq_number", "client", "project_title", "total_quoted_amount", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("rfq_number", "client__company_name", "project_title")
    readonly_fields = tuple(field.name for field in B2BQuoteRequest._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")
