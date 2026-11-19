from django.contrib import admin
from .models import JarirDiscountCard


@admin.register(JarirDiscountCard)
class JarirDiscountCardAdmin(admin.ModelAdmin):
    list_display = ("card_number", "customer", "barcode", "points_balance", "is_active", "issued_at", "expires_at")
    list_filter = ("is_active", "issued_at")
    search_fields = ("card_number", "barcode", "customer__name", "customer__phone")
    readonly_fields = ("card_number", "barcode", "issued_at")
