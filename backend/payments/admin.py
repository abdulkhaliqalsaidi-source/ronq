from django.contrib import admin
from django.utils import timezone
from .models import PaymentMethod, PaymentProof


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "account_number", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    ordering = ["sort_order"]


@admin.register(PaymentProof)
class PaymentProofAdmin(admin.ModelAdmin):
    list_display = ("order", "method", "reference_number", "status", "reviewed_by", "reviewed_at")
    list_filter = ("status", "method")
    readonly_fields = ("order", "method", "reference_number", "receipt_preview", "created_at")
    actions = ["confirm_proofs", "reject_proofs"]

    def receipt_preview(self, obj):
        if obj.receipt_image:
            from django.utils.html import format_html
            from django.urls import reverse
            url = reverse("protected-receipt", kwargs={"proof_id": obj.pk})
            return format_html('<a href="{}" target="_blank" rel="noopener" style="font-weight:bold; color:#1B5E20;">📄 عرض إشعار التحويل المحمي (آمن)</a>', url)
        return "لا توجد صورة مرفقة"
    receipt_preview.short_description = "إشعار التحويل"

    def confirm_proofs(self, request, queryset):
        updated = queryset.filter(status=PaymentProof.Status.PENDING).update(
            status=PaymentProof.Status.CONFIRMED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )
        self.message_user(request, f"تم تأكيد {updated} إثبات دفع.")
    confirm_proofs.short_description = "تأكيد الإثباتات المحددة"

    def reject_proofs(self, request, queryset):
        updated = queryset.filter(status=PaymentProof.Status.PENDING).update(
            status=PaymentProof.Status.REJECTED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )
        self.message_user(request, f"تم رفض {updated} إثبات دفع.")
    reject_proofs.short_description = "رفض الإثباتات المحددة"
