"""
orders.models

Critical design decisions (Spec §5):
1. Stock reservation: create_order() runs inside transaction.atomic() with
   select_for_update() to prevent overselling under concurrent requests.
2. Price snapshot: OrderItem.unit_price is set at creation from Product.price
   and never updated — even if the product price changes later.
3. Total calculation: always done server-side (subtotal + zone.delivery_fee).
4. State machine: ALLOWED_TRANSITIONS defines the only legal moves.
   transition_to() raises InvalidOrderTransition for illegal moves.
5. Stock return: cancel_order() returns stock once only, guarded by checking
   current status before writing.
6. Order number: human-readable, zero-padded, generated from pk after first save.
"""
from decimal import Decimal
from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils.crypto import get_random_string


# ---------------------------------------------------------------------------
# State machine definition — single source of truth (Spec §4)
# ---------------------------------------------------------------------------

class OrderStatus(models.TextChoices):
    NEW = "new", "جديد"
    CONFIRMED = "confirmed", "مؤكد"
    OUT_FOR_DELIVERY = "out_for_delivery", "في الطريق"
    DELIVERED = "delivered", "تم التسليم"
    CANCELLED = "cancelled", "ملغى"
    REJECTED_ON_DELIVERY = "rejected_on_delivery", "مرفوض عند التسليم"


# Legal transitions: {from_status: [allowed_to_statuses]}
ALLOWED_TRANSITIONS: dict[str, list[str]] = {
    OrderStatus.NEW: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
    OrderStatus.CONFIRMED: [OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED],
    OrderStatus.OUT_FOR_DELIVERY: [OrderStatus.DELIVERED, OrderStatus.REJECTED_ON_DELIVERY],
    OrderStatus.DELIVERED: [],
    OrderStatus.CANCELLED: [],
    OrderStatus.REJECTED_ON_DELIVERY: [],
}

# Statuses where stock should be returned on cancellation
STOCK_RETURN_STATUSES = {OrderStatus.NEW, OrderStatus.CONFIRMED, OrderStatus.OUT_FOR_DELIVERY}


class InvalidOrderTransition(Exception):
    """Raised when an illegal status transition is attempted."""
    pass


# ---------------------------------------------------------------------------
# Order model
# ---------------------------------------------------------------------------

class Order(models.Model):
    # Human-readable unique number like "YE-000042"
    number = models.CharField("رقم الطلب", max_length=20, unique=True, blank=True)

    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT,
        related_name="orders", verbose_name="العميل",
    )
    # Snapshot of customer name/phone at order time (customer can update later)
    customer_name = models.CharField("اسم العميل", max_length=120)
    phone = models.CharField("رقم الهاتف", max_length=20)
    country_code = models.CharField("رمز دولة الشحن", max_length=2, default="SA")
    city = models.CharField("المدينة", max_length=120, blank=True)
    region = models.CharField("المنطقة أو الولاية", max_length=120, blank=True)
    postal_code = models.CharField("الرمز البريدي", max_length=32, blank=True)
    currency_code = models.CharField("رمز العملة", max_length=3, default="SAR")

    zone = models.ForeignKey(
        "delivery.Zone", on_delete=models.PROTECT,
        verbose_name="منطقة التوصيل",
    )
    address_text = models.TextField("العنوان")
    landmark = models.CharField("أقرب معلم", max_length=200, blank=True)

    # Optional GPS (Spec §4)
    location_lat = models.DecimalField(
        "خط العرض", max_digits=9, decimal_places=6, null=True, blank=True
    )
    location_lng = models.DecimalField(
        "خط الطول", max_digits=9, decimal_places=6, null=True, blank=True
    )

    payment_method = models.ForeignKey(
        "payments.PaymentMethod", on_delete=models.PROTECT,
        verbose_name="طريقة الدفع",
    )

    # Fulfillment (Delivery vs Click & Collect in Branch)
    class FulfillmentType(models.TextChoices):
        DELIVERY = "delivery", "توصيل للمنزل"
        PICKUP = "pickup", "استلام من المعرض (Click & Collect)"

    fulfillment_type = models.CharField(
        "نوع الاستلام", max_length=20,
        choices=FulfillmentType.choices, default=FulfillmentType.DELIVERY,
    )
    pickup_branch = models.ForeignKey(
        "core.StoreBranch", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="pickup_orders",
        verbose_name="فرع الاستلام المختار",
    )
    pickup_pin = models.CharField("رمز استلام الطلب من المعرض (PIN)", max_length=6, blank=True)
    pickup_ready_at = models.DateTimeField("تاريخ جاهزية الطلب بالمعرض", null=True, blank=True)
    picked_up_at = models.DateTimeField("تاريخ الاستلام من المعرض", null=True, blank=True)

    # Courier Assignment & Delivery tracking (Phase 2 Spec §2)
    courier = models.ForeignKey(
        "delivery.Courier", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="orders",
        verbose_name="المندوب",
    )
    assigned_at = models.DateTimeField("تاريخ الإسناد", null=True, blank=True)
    delivered_at = models.DateTimeField("تاريخ التسليم", null=True, blank=True)
    rejection_reason = models.TextField("سبب الرفض عند الاستلام", blank=True)

    # Financials — computed server-side, stored for history
    subtotal = models.DecimalField("المجموع الفرعي", max_digits=14, decimal_places=2)
    delivery_fee = models.DecimalField("رسوم التوصيل", max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField("مبلغ الخصم", max_digits=14, decimal_places=2, default=0.00)
    coupon_code = models.CharField("كود الكوبون المطبق", max_length=50, blank=True)
    vat_amount = models.DecimalField("مبلغ ضريبة القيمة المضافة (15%)", max_digits=14, decimal_places=2, default=0.00)
    total = models.DecimalField("الإجمالي النهائي", max_digits=14, decimal_places=2)

    status = models.CharField(
        "الحالة", max_length=25,
        choices=OrderStatus.choices, default=OrderStatus.NEW,
    )
    payment_status = models.CharField(
        "حالة السداد", max_length=25,
        default="unpaid",
        choices=[("unpaid", "غير مدفوع"), ("paid", "مدفوع بنجاح"), ("refunded", "مسترجع")],
    )
    notes = models.TextField("ملاحظات العميل", blank=True)
    created_at = models.DateTimeField("تاريخ الطلب", auto_now_add=True)

    class Meta:
        verbose_name = "طلب"
        verbose_name_plural = "الطلبات"
        ordering = ["-created_at"]

    def __str__(self):
        return f"طلب {self.number} — {self.customer_name}"

    def save(self, *args, **kwargs):
        if not self.number:
            import secrets
            # Cryptographically secure, unguessable, human-readable order number
            # Uses 32 characters (no ambiguous 0, O, 1, I) -> 32^6 = ~1.07 billion space
            alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
            while True:
                candidate = f"JR-{''.join(secrets.choice(alphabet) for _ in range(6))}"
                if not Order.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
        super().save(*args, **kwargs)

    # ------------------------------------------------------------------
    # State machine
    # ------------------------------------------------------------------

    def transition_to(self, new_status: str, changed_by=None, note: str = "", rejection_reason: str = "") -> None:
        """
        Move order to new_status via the central change_status service.
        Guarantees atomicity, row locks, stock returns, and OrderStatusEvent logging.
        """
        from .services import change_status
        change_status(
            self, new_status,
            changed_by=changed_by,
            note=note,
            rejection_reason=rejection_reason,
        )

    def _return_stock(self) -> None:
        """
        Add quantities back to product stock.
        Called ONLY from change_status() inside an atomic transaction.
        """
        for item in self.items.select_related("product"):
            from django.db.models import F
            from catalog.models import Product
            Product.objects.filter(pk=item.product_id).update(
                stock_quantity=F("stock_quantity") + item.quantity
            )


# ---------------------------------------------------------------------------
# OrderStatusEvent model — Append-only audit trail (Phase 2 Spec §2 & §3)
# ---------------------------------------------------------------------------

class OrderStatusEvent(models.Model):
    """
    Append-only log of all order status changes.
    Cannot be modified or deleted.
    """

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE,
        related_name="events", verbose_name="الطلب",
    )
    from_status = models.CharField(
        "من حالة", max_length=25,
        choices=OrderStatus.choices, blank=True,
    )
    to_status = models.CharField(
        "إلى حالة", max_length=25,
        choices=OrderStatus.choices,
    )
    changed_by = models.ForeignKey(
        "auth.User", on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="order_status_events",
        verbose_name="غيّره",
    )
    note = models.TextField("ملاحظة", blank=True)
    created_at = models.DateTimeField("تاريخ التغيير", auto_now_add=True)

    class Meta:
        verbose_name = "حدث حالة الطلب"
        verbose_name_plural = "سجل حالات الطلب"
        ordering = ["created_at", "pk"]
        get_latest_by = ["created_at", "pk"]

    def __str__(self):
        return f"{self.order.number}: {self.from_status or '—'} → {self.to_status}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("سجل أحداث حالة الطلب للقراءة والإضافة فقط ولا يمكن تعديله.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("سجل أحداث حالة الطلب لا يمكن حذفه.")


# ---------------------------------------------------------------------------
# OrderItem model
# ---------------------------------------------------------------------------

class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE,
        related_name="items", verbose_name="الطلب",
    )
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.PROTECT,
        verbose_name="المنتج",
    )
    # Price snapshot — NEVER changes (Spec §5 rule 3)
    product_name = models.CharField("اسم المنتج", max_length=200)
    unit_price = models.DecimalField("سعر الوحدة", max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField("الكمية")

    class Meta:
        verbose_name = "بند الطلب"
        verbose_name_plural = "بنود الطلب"

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


class StockReservation(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="stock_reservations",
        verbose_name="الطلب المرتبط",
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        verbose_name="المنتج",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="المتغير",
    )
    quantity = models.PositiveIntegerField("الكمية المحجوزة")
    expires_at = models.DateTimeField("تاريخ انتهاء الحجز (15 دقيقة)")
    is_released = models.BooleanField("تم فك الحجز", default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "حجز مخزون مؤقت"
        verbose_name_plural = "حجوزات المخزون المؤقتة"
        ordering = ["-created_at"]

    def __str__(self):
        return f"حجز {self.quantity} من {self.product.name} للطلب {self.order.number}"


class OrderItemSerial(models.Model):
    order_item = models.ForeignKey(
        OrderItem,
        on_delete=models.CASCADE,
        related_name="serials",
        verbose_name="بند الطلب",
    )
    serial_number = models.CharField("الرقم التسلسلي / IMEI للجهاز", max_length=64, db_index=True)
    scanned_at = models.DateTimeField("تاريخ المسح", auto_now_add=True)
    scanned_by = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="الموظف الفاحص",
    )

    class Meta:
        verbose_name = "رقم تسلسلي لجهاز (IMEI / Serial)"
        verbose_name_plural = "أرقام الأجهزة التسلسلية (IMEI / Serials)"
        ordering = ["scanned_at"]

    def __str__(self):
        return f"{self.order_item.product_name} — S/N: {self.serial_number}"


