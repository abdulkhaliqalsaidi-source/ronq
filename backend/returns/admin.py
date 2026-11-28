from django.contrib import admin
from .models import CreditNote, ReturnItem, ReturnRequest


class ReturnItemInline(admin.TabularInline):
    model = ReturnItem
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in ReturnItem._meta.fields)

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ("number", "order", "reason", "refund_method", "status", "created_at")
    list_filter = ("status", "reason", "refund_method", "created_at")
    search_fields = ("number", "order__number", "customer__phone")
    readonly_fields = tuple(field.name for field in ReturnRequest._meta.fields)
    inlines = [ReturnItemInline]
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ("credit_note_number", "return_request", "amount", "vat_amount", "issued_at")
    search_fields = ("credit_note_number", "return_request__number")
    readonly_fields = tuple(field.name for field in CreditNote._meta.fields)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")

    def has_delete_permission(self, request, obj=None):
        return False
