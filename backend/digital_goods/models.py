"""Legacy digital-fulfillment schema retained for historical database records."""

from django.db import models


class DigitalProductMetadata(models.Model):
    product = models.OneToOneField(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="digital_details",
        verbose_name="المنتج الرقمي",
    )
    platform = models.CharField(
        "المنصة / النظام",
        max_length=50,
        blank=True,
        help_text="مثال: PlayStation Network, Apple Store, Xbox, Steam, Windows",
    )
    region = models.CharField(
        "المنطقة / المتجر",
        max_length=50,
        default="المتجر السعودي (SA)",
    )
    redemption_instructions = models.TextField("خطوات التفعيل والاستخدام")

    class Meta:
        verbose_name = "تفاصيل منتج رقمي"
        verbose_name_plural = "تفاصيل المنتجات الرقمية"

    def __str__(self):
        return f"{self.product.name} ({self.platform} — {self.region})"


class DigitalCode(models.Model):
    """Encrypted historical code record; import, assignment, and reveal are disabled."""

    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="digital_codes",
        verbose_name="المنتج",
    )
    encrypted_code = models.CharField("الرمز المشفر (Ciphertext)", max_length=512)
    batch_number = models.CharField("رقم الدفعة", max_length=64, blank=True)
    assigned_order_item = models.OneToOneField(
        "orders.OrderItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="digital_code",
        verbose_name="بند الطلب المصروف له",
    )
    is_assigned = models.BooleanField("تم الصرف للعميل", default=False, db_index=True)
    assigned_at = models.DateTimeField("تاريخ الصرف", null=True, blank=True)
    revealed_at = models.DateTimeField("تاريخ كشف العميل للرمز", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "رمز رقمي (بطاقة / مفتاح ترخيص)"
        verbose_name_plural = "مخزون الرموز الرقمية (Digital Vault)"
        ordering = ["-created_at"]

    def __str__(self):
        status = "مصروف" if self.is_assigned else "متاح بالمخزن"
        return f"{self.product.name} (دفعة {self.batch_number or '1'}) — [{status}]"

class DigitalDownloadFile(models.Model):
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="downloadable_files",
        verbose_name="المنتج",
    )
    title = models.CharField("عنوان الملف (مثال: كتاب PDF كامل)", max_length=150)
    file = models.FileField("الملف المحمي", upload_to="digital/vault_files/")
    file_format = models.CharField("نوع الملف", max_length=20, default="PDF")
    download_limit = models.PositiveIntegerField("الحد الأقصى لمرات التحميل", default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ملف رقمي قابل للتحميل"
        verbose_name_plural = "ملفات رقمية قابلة للتحميل"

    def __str__(self):
        return f"{self.product.name} — {self.title}"
