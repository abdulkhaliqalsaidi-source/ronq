from django.contrib import admin
from .models import RepairTicket


@admin.register(RepairTicket)
class RepairTicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_number", "customer", "device_name", "serial_imei", "status", "is_covered_under_warranty", "created_at")
    list_filter = ("status", "is_covered_under_warranty", "created_at")
    search_fields = ("ticket_number", "device_name", "serial_imei", "customer__name", "customer__phone")
    readonly_fields = tuple(field.name for field in RepairTicket._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")
