import secrets
from decimal import Decimal
from django.db import models


class CorporateClient(models.Model):
    company_name = models.CharField("اسم الشركة / الجهة", max_length=200)
    cr_number = models.CharField("رقم السجل التجاري (CR)", max_length=30, unique=True)
    vat_number = models.CharField("الرقم الضريبي للشركة (VAT)", max_length=30)
    contact_name = models.CharField("اسم مسؤول المشتريات", max_length=120)
    email = models.EmailField("البريد الإلكتروني الرسمي")
    phone = models.CharField("رقم التواصل", max_length=20)
    city = models.CharField("المدينة", max_length=100)
    credit_limit = models.DecimalField("الحد الائتماني المعتمد (ر.س)", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    is_approved = models.BooleanField("حساب معتمد للشركات", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "عميل شركات (B2B Client)"
        verbose_name_plural = "عملاء الشركات والجهات (B2B Clients)"
        ordering = ["company_name"]

    def __str__(self):
        return f"{self.company_name} (سجل: {self.cr_number})"


class B2BQuoteRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "قيد إعداد عرض السعر"
        QUOTE_SENT = "quote_sent", "تم إرسال عرض السعر المعتمد"
        ACCEPTED = "accepted", "تم قبول العرض من الشركة"
        PO_ISSUED = "po_issued", "تم إصدار أمر الشراء (PO)"
        REJECTED = "rejected", "ملغى / مرفوض"

    rfq_number = models.CharField("رقم طلب التسعير (RFQ)", max_length=20, unique=True, blank=True)
    client = models.ForeignKey(
        CorporateClient,
        on_delete=models.CASCADE,
        related_name="quotes",
        verbose_name="الجهة الطالبة",
    )
    requested_items = models.JSONField("قائمة الأصناف والكميات المطلوبة", default=list)
    project_title = models.CharField("عنوان المشروع أو المناقصة", max_length=200, blank=True)
    total_quoted_amount = models.DecimalField("إجمالي العرض المالي", max_digits=14, decimal_places=2, null=True, blank=True)
    status = models.CharField("حالة عرض السعر", max_length=30, choices=Status.choices, default=Status.PENDING)
    admin_notes = models.TextField("ملاحظات المبيعات وعروض الأسعار", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "طلب تسعير شركات (RFQ)"
        verbose_name_plural = "طلبات عروض أسعار الشركات (B2B RFQs)"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.rfq_number} — {self.client.company_name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.rfq_number:
            alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
            self.rfq_number = f"RFQ-{''.join(secrets.choice(alphabet) for _ in range(6))}"
        super().save(*args, **kwargs)
