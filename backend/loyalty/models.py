import secrets
from decimal import Decimal
from django.db import models


class JarirDiscountCard(models.Model):
    customer = models.OneToOneField(
        "customers.Customer",
        on_delete=models.CASCADE,
        related_name="jdc_card",
        verbose_name="العميل صاحب البطاقة",
    )
    card_number = models.CharField("رقم بطاقة خصم جرير", max_length=20, unique=True, db_index=True)
    barcode = models.CharField("الباركود المطبوع", max_length=30, unique=True)
    points_balance = models.PositiveIntegerField("رصيد نقاط المكافآت", default=0)
    discount_rate_books = models.DecimalField("نسبة خصم الكتب (%)", max_digits=5, decimal_places=2, default=Decimal("10.00"))
    is_active = models.BooleanField("سارية المفعول", default=True, db_index=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField("تاريخ انتهاء الصلاحية", null=True, blank=True)

    class Meta:
        verbose_name = "بطاقة خصم جرير (JDC)"
        verbose_name_plural = "بطاقات خصم جرير (Jarir Discount Cards)"
        ordering = ["-issued_at"]

    def __str__(self):
        return f"بطاقة جرير {self.card_number} — {self.customer.name}"

    def save(self, *args, **kwargs):
        if not self.card_number:
            num = f"{secrets.randbelow(100_000_000):08d}"
            self.card_number = f"JDC{num}"
            self.barcode = f"628100{num}"
        super().save(*args, **kwargs)
