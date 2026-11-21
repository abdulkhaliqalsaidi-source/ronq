import secrets
from decimal import Decimal
from django.db import models


class ReturnRequest(models.Model):
    class Reason(models.TextChoices):
        DEFECTIVE = "defective", "عطل فني أو مصنعي"
        WRONG_ITEM = "wrong_item", "استلام منتج غير مطابق للمواصفات"
        CHANGE_MIND = "change_mind", "تغيير الرأي (غير مفتوح وبحالته الأصلية)"
        DAMAGED_IN_SHIPPING = "damaged_in_shipping", "تلف الصندوق أثناء الشحن"

    class Status(models.TextChoices):
        PENDING = "pending", "قيد المراجعة"
        APPROVED = "approved", "تمت الموافقة المبدئية"
        RECEIVED = "received", "تم استلام المنتج بالمعرض / المستودع"
        REFUNDED = "refunded", "تم الاسترجاع وإصدار الإشعار الدائن"
        REJECTED = "rejected", "طلب الاسترجاع مرفوض"

    class RefundMethod(models.TextChoices):
        ORIGINAL_PAYMENT = "original_payment", "نفس وسيلة الدفع الأصلية"
        STORE_VOUCHER = "store_voucher", "قسيمة مشتريات إلكترونية من مداد"

    number = models.CharField("رقم طلب الاسترجاع", max_length=20, unique=True, blank=True)
    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.CASCADE,
        related_name="return_requests",
        verbose_name="الطلب الأصلي",
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.CASCADE,
        related_name="return_requests",
        verbose_name="العميل",
    )
    reason = models.CharField("سبب الاسترجاع", max_length=30, choices=Reason.choices)
    status = models.CharField("حالة الطلب", max_length=20, choices=Status.choices, default=Status.PENDING)
    refund_method = models.CharField("طريقة استرداد المبلغ", max_length=30, choices=RefundMethod.choices, default=RefundMethod.ORIGINAL_PAYMENT)
    customer_notes = models.TextField("ملاحظات العميل والتفاصيل", blank=True)
    admin_notes = models.TextField("ملاحظات الفحص الفني والإدارة", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "طلب استرجاع (RMA)"
        verbose_name_plural = "طلبات الاسترجاع والاستبدال (RMA)"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.number} للطلب {self.order.number} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.number:
            alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
            self.number = f"RMA-{''.join(secrets.choice(alphabet) for _ in range(6))}"
        super().save(*args, **kwargs)


class ReturnItem(models.Model):
    return_request = models.ForeignKey(
        ReturnRequest,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="طلب الاسترجاع",
    )
    order_item = models.ForeignKey(
        "orders.OrderItem",
        on_delete=models.CASCADE,
        verbose_name="بند الطلب المسترجع",
    )
    quantity = models.PositiveIntegerField("الكمية المسترجعة", default=1)
    reason_detail = models.CharField("وصف المشكلة الدقيق", max_length=255, blank=True)

    class Meta:
        verbose_name = "بند مسترجع"
        verbose_name_plural = "بنود الاسترجاع"

    def __str__(self):
        return f"{self.quantity}x {self.order_item.product_name}"


class CreditNote(models.Model):
    return_request = models.OneToOneField(
        ReturnRequest,
        on_delete=models.CASCADE,
        related_name="credit_note",
        verbose_name="طلب الاسترجاع المرتبط",
    )
    credit_note_number = models.CharField("رقم الإشعار الدائن", max_length=30, unique=True)
    amount = models.DecimalField("المبلغ المسترد (شامل الضريبة)", max_digits=12, decimal_places=2)
    vat_amount = models.DecimalField("مبلغ الضريبة المستردة (15%)", max_digits=12, decimal_places=2)
    zatca_qr_base64 = models.TextField("رمز الاستجابة السريع ZATCA", blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "إشعار دائن (Credit Note)"
        verbose_name_plural = "الإشعارات الدائنة (Credit Notes - ZATCA)"
        ordering = ["-issued_at"]

    def __str__(self):
        return f"إشعار دائن {self.credit_note_number} — {self.amount} ر.س"
