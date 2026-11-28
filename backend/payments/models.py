"""
payments.models

Legacy direct-sale payment records are retained only for read-only order history.
There are no active checkout, gateway, or customer payment-submission flows.
"""
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.deconstruct import deconstructible


import os
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.deconstruct import deconstructible


@deconstructible
class ProtectedMediaStorage(FileSystemStorage):
    """Stores sensitive files (such as customer payment proofs) outside public MEDIA_ROOT."""

    @property
    def base_location(self):
        return str(settings.PROTECTED_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def deconstruct(self):
        return ("payments.models.ProtectedMediaStorage", [], {})


protected_media_storage = ProtectedMediaStorage()


class PaymentMethod(models.Model):
    """Historical payment option referenced by archived order records."""

    class Type(models.TextChoices):
        COD = "cod", "الدفع عند الاستلام"
        WALLET = "wallet", "محفظة إلكترونية / تحويل بنكي"
        MOYASAR = "moyasar", "بطاقة مدى / ائتمانية / Apple Pay (ميسر)"
        TAMARA = "tamara", "تمارا (قسم فاتورتك على دفعات)"
        TABBY = "tabby", "تابي (قسمها على 4 دفعات)"

    name = models.CharField("الاسم", max_length=80)
    type = models.CharField("النوع", max_length=10, choices=Type.choices)
    account_number = models.CharField(
        "رقم الحساب", max_length=50, blank=True,
        help_text="للمحافظ فقط — يُعرض للعميل عند الاختيار"
    )
    instructions = models.TextField(
        "تعليمات الدفع", blank=True,
        help_text="نص يُعرض للعميل بعد اختيار هذه الطريقة"
    )
    is_active = models.BooleanField("مفعّلة", default=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)
    allowed_countries = models.JSONField(
        "الدول المسموح بها", default=list, blank=True,
        help_text="قائمة رموز الدول (ISO 2) مثل ['SA', 'YE']. فارغ = متاح للجميع."
    )
    blocked_countries = models.JSONField(
        "الدول المحظورة", default=list, blank=True,
        help_text="قائمة رموز الدول المستبعدة مثل ['YE']."
    )

    class Meta:
        verbose_name = "طريقة دفع"
        verbose_name_plural = "طرق الدفع"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class PaymentProof(models.Model):
    """
    Historical customer-submitted payment proof retained for read-only reference.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "بانتظار المراجعة"
        CONFIRMED = "confirmed", "تم التأكيد"
        REJECTED = "rejected", "مرفوض"

    # order FK defined via string to avoid circular import with orders app
    order = models.OneToOneField(
        "orders.Order",
        on_delete=models.CASCADE,
        related_name="payment_proof",
        verbose_name="الطلب",
    )
    method = models.ForeignKey(
        PaymentMethod, on_delete=models.PROTECT,
        verbose_name="طريقة الدفع",
    )
    reference_number = models.CharField(
        "رقم العملية", max_length=100, blank=True,
        help_text="رقم المعاملة كما يظهر في تطبيق المحفظة"
    )
    receipt_image = models.ImageField(
        "صورة الإيصال",
        upload_to="receipts/",
        storage=protected_media_storage,
        blank=True,
    )
    status = models.CharField(
        "الحالة", max_length=10,
        choices=Status.choices, default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        get_user_model(), on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="reviewed_proofs",
        verbose_name="راجعه",
    )
    reviewed_at = models.DateTimeField("تاريخ المراجعة", null=True, blank=True)
    created_at = models.DateTimeField("تاريخ الرفع", auto_now_add=True)

    class Meta:
        verbose_name = "إثبات دفع"
        verbose_name_plural = "إثباتات الدفع"
        ordering = ["-created_at"]

    def __str__(self):
        return f"إثبات دفع — طلب {self.order_id} ({self.get_status_display()})"


class PaymentTransaction(models.Model):
    class Gateway(models.TextChoices):
        MOYASAR = "moyasar", "ميسر (Moyasar)"
        TAMARA = "tamara", "تمارا (Tamara)"
        TABBY = "tabby", "تابي (Tabby)"
        COD = "cod", "عند الاستلام (COD)"
        WALLET = "wallet", "تحويل بنكي / محفظة"

    class Status(models.TextChoices):
        INITIATED = "initiated", "قيد المعالجة"
        PAID = "paid", "مدفوع بنجاح"
        FAILED = "failed", "فشلت العملية"
        REFUNDED = "refunded", "مسترجع بالكامل"
        PARTIALLY_REFUNDED = "partially_refunded", "مسترجع جزئياً"

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.CASCADE,
        related_name="transactions",
        verbose_name="الطلب",
    )
    gateway = models.CharField("بوابة الدفع", max_length=30, choices=Gateway.choices)
    transaction_id = models.CharField("معرّف المعاملة الخارجي", max_length=120, unique=True)
    amount = models.DecimalField("المبلغ", max_digits=12, decimal_places=2)
    currency = models.CharField("العملة", max_length=3, default="SAR")
    status = models.CharField("حالة الدفع", max_length=30, choices=Status.choices, default=Status.INITIATED)
    payment_method_type = models.CharField("نوع وسيلة الدفع (مدى / فيزا / أبل باي)", max_length=50, blank=True)
    raw_response = models.JSONField("بيانات الاستجابة من البوابة", default=dict, blank=True)
    error_message = models.TextField("رسالة الخطأ إن وجدت", blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    updated_at = models.DateTimeField("آخر تحديث", auto_now=True)

    class Meta:
        verbose_name = "معاملة دفع إلكتروني"
        verbose_name_plural = "معاملات الدفع الإلكتروني"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_gateway_display()} — {self.transaction_id} ({self.amount} {self.currency})"

