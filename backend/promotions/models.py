from django.db import models
from django.utils import timezone


class Coupon(models.Model):
    class DiscountType(models.TextChoices):
        PERCENTAGE = "percentage", "نسبة مئوية (%)"
        FIXED = "fixed", "مبلغ ثابت (ر.س)"

    code = models.CharField("كود الكوبون", max_length=40, unique=True, db_index=True)
    description = models.CharField("الوصف الترويجي", max_length=200, blank=True)
    discount_type = models.CharField("نوع الخصم", max_length=20, choices=DiscountType.choices, default=DiscountType.PERCENTAGE)
    discount_value = models.DecimalField("قيمة الخصم", max_digits=10, decimal_places=2)
    min_order_amount = models.DecimalField("الحد الأدنى لقيمة الطلب", max_digits=10, decimal_places=2, default=0.00)
    max_discount = models.DecimalField("الحد الأقصى للخصم (للنسب المئوية)", max_digits=10, decimal_places=2, null=True, blank=True)
    usage_limit = models.PositiveIntegerField("الحد الأقصى للاستخدام الإجمالي", null=True, blank=True)
    usage_count = models.PositiveIntegerField("عدد مرات الاستخدام الفعلي", default=0)
    is_active = models.BooleanField("مفعل", default=True, db_index=True)
    valid_from = models.DateTimeField("تاريخ بدء السريان", null=True, blank=True)
    valid_until = models.DateTimeField("تاريخ انتهاء السريان", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "كوبون خصم"
        verbose_name_plural = "كوبونات الخصم"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} ({self.get_discount_type_display()}: {self.discount_value})"

    @property
    def is_valid_now(self) -> bool:
        now = timezone.now()
        if not self.is_active:
            return False
        if self.valid_from and now < self.valid_from:
            return False
        if self.valid_until and now > self.valid_until:
            return False
        if self.usage_limit is not None and self.usage_count >= self.usage_limit:
            return False
        return True


class GiftCard(models.Model):
    code = models.CharField("رقم بطاقة الإهداء", max_length=32, unique=True, db_index=True)
    pin = models.CharField("رمز الأمان (PIN)", max_length=16, blank=True)
    initial_balance = models.DecimalField("الرصيد الابتدائي", max_digits=10, decimal_places=2)
    current_balance = models.DecimalField("الرصيد المتبقي", max_digits=10, decimal_places=2)
    is_active = models.BooleanField("نشطة", default=True, db_index=True)
    expires_at = models.DateTimeField("تاريخ الصلاحية", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "بطاقة إهداء (Gift Card)"
        verbose_name_plural = "بطاقات الإهداء"
        ordering = ["-created_at"]

    def __str__(self):
        return f"بطاقة {self.code} — رصيد: {self.current_balance} ر.س"


class FreeGiftRule(models.Model):
    name = models.CharField("اسم العرض", max_length=150)
    trigger_product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="gift_rules_as_trigger",
        verbose_name="المنتج الأساسي المشروط",
    )
    gift_product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="gift_rules_as_gift",
        verbose_name="الهدية المجانية الممنوحة",
    )
    is_active = models.BooleanField("مفعل", default=True)

    class Meta:
        verbose_name = "قاعدة هدية مجانية"
        verbose_name_plural = "قواعد الهدايا المجانية"

    def __str__(self):
        return f"{self.name} (اشتري {self.trigger_product.name} واحصل على {self.gift_product.name})"


class BankBinPromotion(models.Model):
    name = models.CharField("اسم العرض البنكي", max_length=150)
    bank_name = models.CharField("اسم البنك", max_length=100)
    bin_prefixes = models.JSONField("بادئات أرقام البطاقات المشمولة (BIN)", default=list, help_text="مثال: [\"458838\", \"588845\"]")
    discount_percentage = models.DecimalField("نسبة الخصم المئوية", max_digits=5, decimal_places=2)
    max_discount = models.DecimalField("الحد الأقصى للخصم", max_digits=10, decimal_places=2, default=100.00)
    min_spend = models.DecimalField("الحد الأدنى للشراء", max_digits=10, decimal_places=2, default=200.00)
    is_active = models.BooleanField("مفعل", default=True)

    class Meta:
        verbose_name = "عرض بطاقات بنكية"
        verbose_name_plural = "عروض البطاقات البنكية"

    def __str__(self):
        return f"{self.bank_name}: {self.name} ({self.discount_percentage}%)"
