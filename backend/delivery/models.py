from decimal import Decimal
from django.db import models
from django.conf import settings
from customers.models import validate_international_phone, validate_yemeni_phone


class Zone(models.Model):
    """
    Delivery zone with a fixed flat fee.

    Examples (Spec §4):
      - حدة والسبعين
      - الأصبحي وبيت بوس
      - الحصبة والجراف
      - شملان
    """

    name = models.CharField("اسم المنطقة", max_length=120)
    country_code = models.CharField(
        "رمز الدولة", max_length=2, default="SA",
        help_text="رمز الدولة وفق ISO 3166-1 alpha-2 مثل SA أو AE أو US.",
    )
    delivery_fee = models.DecimalField(
        "رسوم التوصيل", max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="اتركها فارغة لتعطيل الطلبات إلى هذه الوجهة حتى تحديد الرسوم.",
    )
    is_active = models.BooleanField("مفعّلة", default=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "منطقة توصيل"
        verbose_name_plural = "مناطق التوصيل"
        ordering = ["sort_order", "name"]

    def __str__(self):
        fee = f"{self.delivery_fee}" if self.delivery_fee is not None else "رسوم غير محددة"
        return f"{self.name} ({self.country_code} — {fee})"


class YemenDeliveryZone(models.Model):
    """
    International delivery zones to Yemen via 3PL (DHL Express / Aramex International).
    """
    class Carrier(models.TextChoices):
        DHL = "DHL", "DHL Express"
        ARAMEX = "ARAMEX", "Aramex International"

    city_ar = models.CharField("المدينة بالعربية", max_length=100)
    city_en = models.CharField("المدينة بالإنجليزية", max_length=100)
    zone_code = models.CharField("رمز المنطقة", max_length=20, unique=True)
    fee_sar = models.DecimalField("رسوم الشحن (بالريال السعودي)", max_digits=8, decimal_places=2)
    min_days = models.PositiveSmallIntegerField("أدنى مدة للتوصيل بالأيام", default=7)
    max_days = models.PositiveSmallIntegerField("أقصى مدة للتوصيل بالأيام", default=14)
    carrier = models.CharField(
        "الناقل الدولي", max_length=20,
        choices=Carrier.choices, default=Carrier.DHL,
    )
    is_active = models.BooleanField("مفعّلة", default=True)

    class Meta:
        verbose_name = "منطقة شحن اليمن"
        verbose_name_plural = "مناطق شحن اليمن"
        ordering = ["city_ar"]

    def __str__(self):
        return f"{self.city_ar} ({self.zone_code}) — {self.fee_sar} SAR ({self.carrier})"



class Courier(models.Model):
    """
    Delivery courier profile (Phase 2 Spec §2).
    Linked to Django auth User (is_staff=False).
    """

    class CommissionType(models.TextChoices):
        FIXED = "fixed", "مبلغ ثابت"
        PERCENT = "percent", "نسبة مئوية"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="courier_profile", verbose_name="المستخدم",
    )
    name = models.CharField("اسم المندوب", max_length=120)
    phone = models.CharField("رقم الهاتف", max_length=20, unique=True, validators=[validate_yemeni_phone])
    is_active = models.BooleanField("نشط", default=True)
    commission_type = models.CharField(
        "نوع العمولة", max_length=10,
        choices=CommissionType.choices, default=CommissionType.FIXED
    )
    commission_value = models.DecimalField(
        "قيمة العمولة", max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    zones = models.ManyToManyField(
        Zone, blank=True, related_name="couriers", verbose_name="المناطق التي يخدمها"
    )
    created_at = models.DateTimeField("تاريخ التسجيل", auto_now_add=True)

    class Meta:
        verbose_name = "مندوب توصيل"
        verbose_name_plural = "مناديب التوصيل"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.phone})"


class BranchInventory(models.Model):
    branch = models.ForeignKey(
        "core.StoreBranch",
        on_delete=models.CASCADE,
        related_name="inventory_items",
        verbose_name="معرض جرير",
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="branch_inventories",
        verbose_name="المنتج",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="الخيار (المتغير)",
    )
    quantity = models.PositiveIntegerField("الكمية المتوفرة بالمعرض", default=0)
    shelf_location = models.CharField("موقع الرف في المعرض", max_length=60, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "مخزون فرع"
        verbose_name_plural = "مخزون الفروع (Omnichannel Inventory)"
        unique_together = ("branch", "product", "variant")

    def __str__(self):
        return f"{self.branch.name} — {self.product.name}: {self.quantity} متوفر"


class Shipment(models.Model):
    class Carrier(models.TextChoices):
        ARAMEX = "aramex", "أرامكس (Aramex)"
        SMSA = "smsa", "سمسا إكسبريس (SMSA Express)"
        SPL = "spl", "سبل - البريد السعودي (SPL)"
        JARIR_FLEET = "jarir_fleet", "أسطول جرير الخاص"

    class Status(models.TextChoices):
        MANIFESTED = "manifested", "تم إصدار البوليصة"
        PICKED_UP = "picked_up", "تم استلام الطرد من المستودع"
        IN_TRANSIT = "in_transit", "في الطريق بين المدن"
        OUT_FOR_DELIVERY = "out_for_delivery", "خرج للتسليم مع المندوب"
        DELIVERED = "delivered", "تم التسليم بنجاح"
        FAILED = "failed", "تعذر التسليم"

    order = models.OneToOneField(
        "orders.Order",
        on_delete=models.CASCADE,
        related_name="shipment",
        verbose_name="الطلب",
    )
    carrier = models.CharField("شركة الشحن", max_length=30, choices=Carrier.choices, default=Carrier.JARIR_FLEET)
    tracking_number = models.CharField("رقم التتبع", max_length=80, unique=True, db_index=True)
    label_url = models.URLField("رابط بوليصة الشحن (PDF)", blank=True)
    status = models.CharField("حالة الشحنة", max_length=30, choices=Status.choices, default=Status.MANIFESTED)
    tracking_events = models.JSONField("محطات التتبع المسجلة", default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "شحنة ناقل"
        verbose_name_plural = "شحنات النواقل والشركات"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_carrier_display()} — {self.tracking_number} ({self.get_status_display()})"

