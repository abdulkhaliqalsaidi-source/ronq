from django.contrib import admin
from .models import Order, OrderItem, OrderStatusEvent
from .models import InvalidOrderTransition
from .services import change_status


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "unit_price", "quantity", "line_total")
    fields = ("product_name", "unit_price", "quantity", "line_total")

    def line_total(self, obj):
        return obj.line_total
    line_total.short_description = "الإجمالي"

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class OrderStatusEventInline(admin.TabularInline):
    """Append-only audit trail displayed in Order admin (Phase 2 Spec §6)."""
    model = OrderStatusEvent
    extra = 0
    readonly_fields = ("from_status", "to_status", "changed_by", "note", "created_at")
    fields = ("from_status", "to_status", "changed_by", "note", "created_at")
    ordering = ["-created_at"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "number", "customer_name", "phone", "zone", "courier",
        "total", "payment_method", "status", "created_at",
    )
    list_filter = ("status", "payment_method", "zone", "courier", "created_at")
    search_fields = ("number", "customer_name", "phone")
    readonly_fields = (
        "number", "customer", "customer_name", "phone",
        "subtotal", "delivery_fee", "total", "status",
        "assigned_at", "delivered_at", "rejection_reason",
        "created_at", "currency_code",
    )
    inlines = [OrderItemInline, OrderStatusEventInline]
    ordering = ["-created_at"]

    fieldsets = (
        ("الطلب", {"fields": ("number", "status", "created_at", "notes")}),
        ("العميل", {"fields": ("customer", "customer_name", "phone")}),
        ("المندوب والتوصيل", {
            "fields": (
                "zone", "country_code", "city", "region", "postal_code",
                "courier", "assigned_at", "delivered_at",
                "rejection_reason", "address_text", "landmark",
                "location_lat", "location_lng"
            )
        }),
        ("المدفوعات", {"fields": ("payment_method", "currency_code", "subtotal", "delivery_fee", "total")}),
    )

    actions = ["confirm_orders", "mark_out_for_delivery", "mark_delivered", "cancel_orders"]

    def _transition_action(self, request, queryset, new_status, label):
        success = 0
        for order in queryset:
            try:
                change_status(
                    order, new_status,
                    changed_by=request.user,
                    note=f"إجراء لوحة الإدارة: {label}",
                )
                success += 1
            except InvalidOrderTransition as e:
                self.message_user(request, f"طلب {order.number}: {e}", level="warning")
        if success:
            self.message_user(request, f"تم تحديث {success} طلب إلى '{label}'.")

    def confirm_orders(self, request, queryset):
        self._transition_action(request, queryset, "confirmed", "مؤكد")
    confirm_orders.short_description = "تأكيد الطلبات المحددة"

    def mark_out_for_delivery(self, request, queryset):
        self._transition_action(request, queryset, "out_for_delivery", "في الطريق")
    mark_out_for_delivery.short_description = "تحديث: في الطريق"

    def mark_delivered(self, request, queryset):
        self._transition_action(request, queryset, "delivered", "تم التسليم")
    mark_delivered.short_description = "تحديث: تم التسليم"

    def cancel_orders(self, request, queryset):
        self._transition_action(request, queryset, "cancelled", "ملغى")
    cancel_orders.short_description = "إلغاء الطلبات المحددة"


@admin.register(OrderStatusEvent)
class OrderStatusEventAdmin(admin.ModelAdmin):
    """Read-only global status change event log."""
    list_display = ("order", "from_status", "to_status", "changed_by", "created_at")
    list_filter = ("to_status", "from_status", "created_at")
    search_fields = ("order__number", "note", "changed_by__username")
    readonly_fields = ("order", "from_status", "to_status", "changed_by", "note", "created_at")
    ordering = ["-created_at"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
