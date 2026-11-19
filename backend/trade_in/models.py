from decimal import Decimal
from django.db import models


class TradeInDeviceModel(models.Model):
    brand = models.ForeignKey(
        "catalog.Brand",
        on_delete=models.CASCADE,
        related_name="trade_in_devices",
        verbose_name="العلامة التجارية",
    )
    name = models.CharField("اسم الجهاز وطرازه", max_length=150)
    base_value = models.DecimalField("القيمة التقديرية للجهاز بحالة ممتازة", max_digits=10, decimal_places=2)
    is_active = models.BooleanField("متاح للتقييم والاستبدال", default=True)

    class Meta:
        verbose_name = "طراز جهاز للاستبدال"
        verbose_name_plural = "أجهزة الاستبدال (Trade-In Devices)"
        ordering = ["brand", "name"]

    def __str__(self):
        return f"{self.brand.name} — {self.name} ({self.base_value} ر.س)"


class TradeInQuote(models.Model):
    class ScreenCondition(models.TextChoices):
        FLAWLESS = "flawless", "سليمة تماماً وخالية من الخدوش"
        MINOR_SCRATCHES = "minor_scratches", "خدوش سطحية خفيفة"
        CRACKED = "cracked", "كسور أو خطوط في الشاشة"

    class BodyCondition(models.TextChoices):
        FLAWLESS = "flawless", "كالجديد تماماً"
        NORMAL_WEAR = "normal_wear", "استخدام طبيعي مع علامات خفيفة"
        DAMAGED = "damaged", "صدمات أو خدوش واضحة"

    class Status(models.TextChoices):
        ESTIMATED = "estimated", "تقدير إلكتروني مبدئي"
        HANDED_OVER = "handed_over", "تم فحص وتسليم الجهاز بالمعرض"
        VOUCHER_ISSUED = "voucher_issued", "تم إصدار قسيمة الشراء للمشتري"

    customer_phone = models.CharField("رقم جوال العميل", max_length=20)
    device_model = models.ForeignKey(
        TradeInDeviceModel,
        on_delete=models.CASCADE,
        verbose_name="طراز الجهاز",
    )
    screen_condition = models.CharField("حالة الشاشة", max_length=30, choices=ScreenCondition.choices)
    body_condition = models.CharField("حالة الهيكل الخارجي", max_length=30, choices=BodyCondition.choices)
    estimated_voucher_value = models.DecimalField("قيمة قسيمة الاستبدال المقدرة", max_digits=10, decimal_places=2)
    status = models.CharField("حالة التقدير", max_length=30, choices=Status.choices, default=Status.ESTIMATED)
    voucher_code = models.CharField("كود القسيمة بعد الاعتماد بالفرع", max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "طلب تقييم استبدال جهاز (Trade-In)"
        verbose_name_plural = "طلبات تقييم الاستبدال (Trade-In Quotes)"
        ordering = ["-created_at"]

    def __str__(self):
        return f"تقييم {self.device_model.name} — {self.estimated_voucher_value} ر.س ({self.customer_phone})"
