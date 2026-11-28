from django.contrib import admin
from .models import TradeInDeviceModel, TradeInQuote


@admin.register(TradeInDeviceModel)
class TradeInDeviceModelAdmin(admin.ModelAdmin):
    list_display = ("name", "brand", "base_value", "is_active")
    list_filter = ("brand", "is_active")
    search_fields = ("name", "brand__name")
    readonly_fields = tuple(field.name for field in TradeInDeviceModel._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")


@admin.register(TradeInQuote)
class TradeInQuoteAdmin(admin.ModelAdmin):
    list_display = ("device_model", "customer_phone", "screen_condition", "body_condition", "estimated_voucher_value", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("customer_phone", "device_model__name", "voucher_code")
    readonly_fields = tuple(field.name for field in TradeInQuote._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")
