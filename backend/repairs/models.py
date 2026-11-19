import secrets
from decimal import Decimal
from django.db import models


class RepairTicket(models.Model):
    class Status(models.TextChoices):
        RECEIVED = "received", "تم استلام الجهاز في المعرض"
        IN_DIAGNOSIS = "in_diagnosis", "قيد الفحص والتشخيص الفني"
        WAITING_PARTS = "waiting_parts", "بانتظار وصول قطع الغيار الأصلية"
        REPAIRED = "repaired", "تم الإصلاح بنجاح والاختبار"
        READY_FOR_PICKUP = "ready_for_pickup", "جاهز للاستلام بالفرع"
        DELIVERED = "delivered", "تم تسليم الجهاز للعميل"

    ticket_number = models.CharField("رقم تذكرة الصيانة", max_length=20, unique=True, blank=True)
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.CASCADE,
        related_name="repair_tickets",
        verbose_name="العميل",
    )
    device_name = models.CharField("اسم الجهاز وطرازه", max_length=150)
    serial_imei = models.CharField("الرقم التسلسلي / IMEI", max_length=64, db_index=True)
    fault_description = models.TextField("وصف العطل والمشكلة")
    status = models.CharField("حالة الصيانة", max_length=30, choices=Status.choices, default=Status.RECEIVED)
    branch = models.ForeignKey(
        "core.StoreBranch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="repair_tickets",
        verbose_name="فرع الاستلام والتسليم",
    )
    is_covered_under_warranty = models.BooleanField("مشمول بضمان جرير / الوكيل", default=True)
    repair_cost = models.DecimalField("تكلفة الصيانة (إن وجدت)", max_digits=10, decimal_places=2, default=Decimal("0.00"))
    technician_notes = models.TextField("تقرير الفني والملاحظات", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "تذكرة صيانة (Jarir Care)"
        verbose_name_plural = "تذاكر الصيانة والضمان (Jarir Care)"
        ordering = ["-created_at"]

    def __str__(self):
        return f"تذكرة {self.ticket_number} — {self.device_name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
            self.ticket_number = f"CARE-{''.join(secrets.choice(alphabet) for _ in range(6))}"
        super().save(*args, **kwargs)
