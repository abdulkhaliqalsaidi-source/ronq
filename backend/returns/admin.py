from django.contrib import admin
from .models import CreditNote, ReturnItem, ReturnRequest


class ReturnItemInline(admin.TabularInline):
    model = ReturnItem
    extra = 0
    readonly_fields = ("order_item", "quantity", "reason_detail")


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ("number", "order", "reason", "refund_method", "status", "created_at")
    list_editable = ("status",)
    list_filter = ("status", "reason", "refund_method", "created_at")
    search_fields = ("number", "order__number", "customer__phone")
    inlines = [ReturnItemInline]


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ("credit_note_number", "return_request", "amount", "vat_amount", "issued_at")
    search_fields = ("credit_note_number", "return_request__number")
    readonly_fields = ("issued_at", "zatca_qr_base64")
