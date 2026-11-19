from django.contrib import admin
from .models import RepairTicket


@admin.register(RepairTicket)
class RepairTicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_number", "customer", "device_name", "serial_imei", "status", "branch", "is_covered_under_warranty", "created_at")
    list_editable = ("status",)
    list_filter = ("status", "is_covered_under_warranty", "branch", "created_at")
    search_fields = ("ticket_number", "device_name", "serial_imei", "customer__name", "customer__phone")
    readonly_fields = ("ticket_number", "created_at", "updated_at")
