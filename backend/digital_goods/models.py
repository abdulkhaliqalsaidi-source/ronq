import base64
from django.conf import settings
from django.db import models
from cryptography.fernet import Fernet


def get_cipher() -> Fernet:
    """Returns a Fernet cipher instance using project secret key."""
    raw_key = getattr(settings, "DIGITAL_VAULT_KEY", None)
    if not raw_key:
        # Stable 32-byte fallback key derived from settings.SECRET_KEY
        key_bytes = (settings.SECRET_KEY[:32].ljust(32, "0")).encode("utf-8")
        raw_key = base64.urlsafe_b64encode(key_bytes).decode("ascii")
    return Fernet(raw_key.encode("ascii") if isinstance(raw_key, str) else raw_key)


def encrypt_digital_code(plaintext: str) -> str:
    """Encrypts digital license code or PIN before storing in database."""
    cipher = get_cipher()
    return cipher.encrypt(plaintext.strip().encode("utf-8")).decode("ascii")


def decrypt_digital_code(ciphertext: str) -> str:
    """Decrypts digital code at the moment of authorized retrieval."""
    cipher = get_cipher()
    return cipher.decrypt(ciphertext.encode("ascii")).decode("utf-8")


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

    def set_plain_code(self, plain_code: str):
        self.encrypted_code = encrypt_digital_code(plain_code)

    def get_plain_code(self) -> str:
        return decrypt_digital_code(self.encrypted_code)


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
