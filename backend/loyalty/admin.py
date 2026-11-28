from django.contrib import admin
from .models import JarirDiscountCard


@admin.register(JarirDiscountCard)
class JarirDiscountCardAdmin(admin.ModelAdmin):
    list_display = ("card_number", "customer", "barcode", "points_balance", "is_active", "issued_at", "expires_at")
    list_filter = ("is_active", "issued_at")
    search_fields = ("card_number", "barcode", "customer__name", "customer__phone")
    readonly_fields = tuple(field.name for field in JarirDiscountCard._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")
