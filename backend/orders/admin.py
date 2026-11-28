from django.contrib import admin

from .models import Order, OrderStatusEvent


@admin.register(Order)
class OrderArchiveAdmin(admin.ModelAdmin):
    list_display = ("number", "customer_name", "phone", "total", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("number", "customer_name", "phone")
    ordering = ("-created_at",)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrderStatusEvent)
class OrderStatusEventAdmin(admin.ModelAdmin):
    list_display = ("order", "from_status", "to_status", "changed_by", "created_at")
    list_filter = ("to_status", "from_status", "created_at")
    search_fields = ("order__number", "note", "changed_by__username")
    readonly_fields = ("order", "from_status", "to_status", "changed_by", "note", "created_at")
    ordering = ("-created_at",)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")

    def has_delete_permission(self, request, obj=None):
        return False
