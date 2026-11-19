from django.contrib import admin
from .models import Zone, Courier


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "country_code", "delivery_fee", "is_active", "sort_order")
    list_filter = ("country_code", "is_active")
    list_editable = ("delivery_fee", "is_active", "sort_order")
    search_fields = ("name", "country_code")
    ordering = ["sort_order", "name"]


@admin.register(Courier)
class CourierAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "commission_type", "commission_value", "is_active", "created_at")
    list_filter = ("is_active", "commission_type")
    list_editable = ("is_active",)
    search_fields = ("name", "phone")
    filter_horizontal = ("zones",)
    ordering = ["name"]

