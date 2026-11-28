"""
core.models — StoreSettings singleton.

Design decision: SingletonModel pattern ensures only one row exists.
get_solo() creates the row on first access; admin uses it exclusively.
"""
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
import re


class SingletonModel(models.Model):
    """Abstract base: enforces only one instance per concrete model."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Prevent accidental deletion via admin
        pass

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class StoreSettings(SingletonModel):
    """
    Global store configuration — editable from Django Admin only.
    All values are optional to allow gradual setup after first deploy.
    """

    # Branding
    store_name = models.CharField("اسم المتجر", max_length=120, default="رَوْنَق")
    tagline = models.CharField("الشعار النصي", max_length=160, blank=True, default="رونقكِ بأفضل سعر")
    logo = models.ImageField("الشعار", upload_to="core/logo/", blank=True)
    favicon = models.ImageField("أيقونة المتصفح (Favicon)", upload_to="core/favicon/", blank=True)
    primary_color = models.CharField(
        "اللون الرئيسي", max_length=7, default="#4A1942",
        help_text="HEX color e.g. #4A1942"
    )
    secondary_color = models.CharField(
        "اللون الثانوي", max_length=7, default="#8B4A6B",
        help_text="HEX color e.g. #8B4A6B"
    )
    accent_color = models.CharField(
        "لون التمييز والعروض", max_length=7, default="#C9A96E",
        help_text="HEX color e.g. #C9A96E"
    )

    # Contact
    whatsapp_number = models.CharField(
        "رقم واتساب", max_length=20, blank=True,
        help_text="بصيغة دولية مثل 9671234567890+"
    )

    # Financials
    currency = models.CharField(
        "رمز العملة", max_length=3, default="SAR",
        help_text="أدخل رمز ISO 4217 من ثلاثة أحرف مثل SAR أو USD أو EUR.",
    )
    usd_rate = models.DecimalField(
        "سعر صرف الدولار (اختياري)", max_digits=10, decimal_places=2,
        null=True, blank=True,
        help_text="إذا تُرك فارغاً لا يُعرض سعر الدولار"
    )

    # Regional & Storefront Display Mode
    class OperatingCountry(models.TextChoices):
        ALL = "ALL", "جميع الدول (متعدد)"
        YE = "YE", "اليمن فقط"
        SA = "SA", "السعودية فقط"

    operating_country = models.CharField(
        "نطاق التشغيل الجغرافي",
        max_length=10,
        choices=OperatingCountry.choices,
        default=OperatingCountry.ALL,
    )
    tax_note = models.CharField(
        "ملاحظة الضريبة أسفل السعر",
        max_length=255,
        blank=True,
        default="",
    )
    footer_description = models.TextField(
        "وصف المتجر في الفوتر",
        blank=True,
        default="",
    )

    class Meta:
        verbose_name = "إعدادات المتجر"
        verbose_name_plural = "إعدادات المتجر"

    def __str__(self):
        return self.store_name

    def clean(self):
        for field in ("primary_color", "secondary_color", "accent_color"):
            value = getattr(self, field)
            if value and (not value.startswith("#") or len(value) != 7):
                raise ValidationError({field: "يجب أن يكون لون HEX صالحاً مثل #1B5E20"})
        currency_code = (self.currency or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", currency_code):
            raise ValidationError({"currency": "أدخل رمز عملة ISO صالحاً من ثلاثة أحرف مثل SAR أو USD."})
        self.currency = currency_code


class NewsletterSubscriber(models.Model):
    email = models.EmailField("البريد الإلكتروني", unique=True)
    is_active = models.BooleanField("مشترك", default=True)
    created_at = models.DateTimeField("تاريخ الاشتراك", auto_now_add=True)

    class Meta:
        verbose_name = "مشترك في النشرة البريدية"
        verbose_name_plural = "المشتركون في النشرة البريدية"
        ordering = ["-created_at"]

    def __str__(self):
        return self.email


class TaxClass(models.Model):
    name = models.CharField("اسم الفئة الضريبية", max_length=100)
    code = models.CharField("كود الضريبة", max_length=30, unique=True)
    rate = models.DecimalField("نسبة الضريبة المئوية", max_digits=5, decimal_places=2, default=15.00)
    is_default = models.BooleanField("الفئة الافتراضية", default=False)

    class Meta:
        verbose_name = "فئة ضريبية"
        verbose_name_plural = "الفئات الضريبية"

    def __str__(self):
        return f"{self.name} ({self.rate}%)"

    def save(self, *args, **kwargs):
        if self.is_default:
            TaxClass.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class HeroBanner(models.Model):
    title = models.CharField("العنوان الرئيسي", max_length=150)
    subtitle = models.CharField("العنوان الفرعي", max_length=200, blank=True)
    image_desktop = models.ImageField("صورة لسطح المكتب", upload_to="core/banners/desktop/")
    image_mobile = models.ImageField("صورة للهاتف", upload_to="core/banners/mobile/", blank=True)
    link_url = models.CharField("رابط التحويل", max_length=300, blank=True)
    badge_text = models.CharField("شارة مميزة (مثال: حصرياً)", max_length=50, blank=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)
    is_active = models.BooleanField("نشط", default=True)
    starts_at = models.DateTimeField("تاريخ البدء", null=True, blank=True)
    ends_at = models.DateTimeField("تاريخ الانتهاء", null=True, blank=True)

    class Meta:
        verbose_name = "بنر رئيسي (Hero Banner)"
        verbose_name_plural = "بنرات الواجهة الرئيسية"
        ordering = ["sort_order", "-id"]

    def __str__(self):
        return self.title


class PromoBanner(models.Model):
    class Position(models.TextChoices):
        HOME_TOP = "home_top", "أعلى الرئيسية"
        HOME_MIDDLE = "home_middle", "منتصف الرئيسية"
        HOME_BOTTOM = "home_bottom", "أسفل الرئيسية"
        SIDEBAR = "sidebar", "الشريط الجانبي"

    title = models.CharField("العنوان", max_length=150)
    image = models.ImageField("صورة البنر", upload_to="core/banners/promo/")
    link_url = models.CharField("رابط التحويل", max_length=300, blank=True)
    position = models.CharField("موضع البنر", max_length=30, choices=Position.choices, default=Position.HOME_MIDDLE)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)
    is_active = models.BooleanField("نشط", default=True)

    class Meta:
        verbose_name = "بنر ترويجي"
        verbose_name_plural = "البنرات الترويجية"
        ordering = ["sort_order", "-id"]

    def __str__(self):
        return f"{self.title} ({self.get_position_display()})"


class StaticPage(models.Model):
    class PageType(models.TextChoices):
        STATIC = "static", "صفحة ثابتة"
        LANDING = "landing", "صفحة هبوط (Landing Page)"

    title = models.CharField("عنوان الصفحة", max_length=150)
    title_en = models.CharField("عنوان الصفحة بالإنجليزية", max_length=150, blank=True)
    slug = models.SlugField("المسار", max_length=160, unique=True, allow_unicode=True)
    page_type = models.CharField(
        "نوع الصفحة",
        max_length=20,
        choices=PageType.choices,
        default=PageType.STATIC,
        db_index=True,
    )
    content = models.TextField("المحتوى بالعربية")
    content_en = models.TextField("المحتوى بالإنجليزية", blank=True)
    meta_title = models.CharField("عنوان SEO", max_length=200, blank=True)
    meta_description = models.TextField("وصف SEO", blank=True)
    canonical_url = models.URLField("الرابط الأساسي (Canonical)", max_length=500, blank=True, default="")
    robots_directive = models.CharField("توجيه الروبوتات", max_length=60, blank=True, default="index, follow")
    focus_keyword = models.CharField("الكلمة المفتاحية المستهدفة", max_length=120, blank=True, default="")
    is_published = models.BooleanField("منشورة", default=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    updated_at = models.DateTimeField("آخر تعديل", auto_now=True)

    class Meta:
        verbose_name = "صفحة ثابتة"
        verbose_name_plural = "الصفحات الثابتة"
        ordering = ["title"]

    def __str__(self):
        return self.title


class FAQItem(models.Model):
    question = models.CharField("السؤال بالعربية", max_length=255)
    question_en = models.CharField("السؤال بالإنجليزية", max_length=255, blank=True)
    answer = models.TextField("الإجابة بالعربية")
    answer_en = models.TextField("الإجابة بالإنجليزية", blank=True)
    category = models.CharField("قسم الأسئلة", max_length=80, default="عام")
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)
    is_active = models.BooleanField("نشط", default=True)

    class Meta:
        verbose_name = "سؤال شائع"
        verbose_name_plural = "الأسئلة الشائعة"
        ordering = ["category", "sort_order"]

    def __str__(self):
        return self.question


class AdminAuditLog(models.Model):
    """
    Tracks critical staff / administrative actions across Jarir platform:
    Price updates, cancellations, refunds, permission changes, stock overrides.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="المستخدم / الموظف",
    )
    action = models.CharField("نوع الإجراء", max_length=60)
    resource_type = models.CharField("نوع السجل", max_length=60)
    resource_id = models.CharField("معرف السجل", max_length=120)
    details = models.JSONField("تفاصيل التغيير", default=dict, blank=True)
    ip_address = models.GenericIPAddressField("عنوان IP", null=True, blank=True)
    created_at = models.DateTimeField("وقت التنفيذ", auto_now_add=True)

    class Meta:
        verbose_name = "سجل تدقيق العمليات"
        verbose_name_plural = "سجلات تدقيق العمليات"
        ordering = ["-created_at"]

    def __str__(self):
        actor = self.user.username if self.user else "System"
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {actor} - {self.action} on {self.resource_type}:{self.resource_id}"


class CurrencyRate(models.Model):
    """Daily exchange rates fetched from external API or configured manually."""
    base_currency = models.CharField("العملة الأساسية", max_length=3, default="SAR")
    target_currency = models.CharField("العملة الهدف", max_length=3)  # 'YER', 'AED', etc.
    rate = models.DecimalField("سعر الصرف", max_digits=18, decimal_places=6)
    fetched_at = models.DateTimeField("تاريخ وساعة التحديث", auto_now_add=True)

    class Meta:
        verbose_name = "سعر صرف العملة"
        verbose_name_plural = "أسعار صرف العملات"
        unique_together = ("base_currency", "target_currency", "fetched_at")
        ordering = ["-fetched_at"]

    def __str__(self):
        return f"1 {self.base_currency} = {self.rate} {self.target_currency} ({self.fetched_at:%Y-%m-%d})"


