from django.contrib import admin

from .models import PaymentProof


@admin.register(PaymentProof)
class PaymentProofArchiveAdmin(admin.ModelAdmin):
    list_display = ("order", "method", "reference_number", "status", "reviewed_by", "reviewed_at", "created_at")
    list_filter = ("status", "created_at")
    readonly_fields = tuple(field.name for field in PaymentProof._meta.fields) + ("receipt_preview",)
    ordering = ("-created_at",)
    actions = None

    def receipt_preview(self, obj):
        if not obj.receipt_image:
            return "لا توجد صورة مرفقة"
        from django.utils.html import format_html
        from django.urls import reverse
        url = reverse("protected-receipt", kwargs={"proof_id": obj.pk})
        return format_html('<a href="{}" target="_blank" rel="noopener">عرض الإيصال المحمي</a>', url)

    receipt_preview.short_description = "إيصال التحويل"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")

    def has_delete_permission(self, request, obj=None):
        return False
