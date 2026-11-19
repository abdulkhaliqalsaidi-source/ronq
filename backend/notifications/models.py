from django.db import models


class NotificationChannel(models.TextChoices):
    EMAIL = "email", "بريد إلكتروني"
    SMS = "sms", "رسالة نصية SMS"
    WHATSAPP = "whatsapp", "واتساب"
    PUSH = "push", "إشعار ويب/تطبيق"


class NotificationStatus(models.TextChoices):
    PENDING = "pending", "قيد الإرسال"
    SENT = "sent", "تم الإرسال"
    FAILED = "failed", "فشل الإرسال"


class NotificationTemplate(models.Model):
    code = models.CharField("رمز القالب", max_length=50, unique=True, db_index=True)
    name = models.CharField("اسم القالب", max_length=100)
    channel = models.CharField("القناة الافتراضية", max_length=20, choices=NotificationChannel.choices, default=NotificationChannel.EMAIL)
    subject_template = models.CharField("قالب الموضوع", max_length=255, blank=True)
    body_template = models.TextField("قالب النص")
    is_active = models.BooleanField("مفعل", default=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    updated_at = models.DateTimeField("تاريخ التحديث", auto_now=True)

    class Meta:
        verbose_name = "قالب إشعار"
        verbose_name_plural = "قوالب الإشعارات"
        ordering = ["code"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class NotificationLog(models.Model):
    recipient = models.CharField("المستلم", max_length=120, db_index=True)
    channel = models.CharField("القناة", max_length=20, choices=NotificationChannel.choices)
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="logs",
        verbose_name="القالب المستخدم",
    )
    subject = models.CharField("الموضوع", max_length=255, blank=True)
    content = models.TextField("محتوى الرسالة")
    status = models.CharField(
        "الحالة",
        max_length=20,
        choices=NotificationStatus.choices,
        default=NotificationStatus.PENDING,
        db_index=True,
    )
    error_message = models.TextField("رسالة الخطأ", blank=True)
    metadata = models.JSONField("بيانات إضافية", default=dict, blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True, db_index=True)
    sent_at = models.DateTimeField("تاريخ الإرسال", null=True, blank=True)

    class Meta:
        verbose_name = "سجل إشعار"
        verbose_name_plural = "سجل الإشعارات"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_channel_display()} إلى {self.recipient} ({self.get_status_display()})"
