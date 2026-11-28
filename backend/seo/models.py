from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from core.models import SingletonModel


DEFAULT_ROBOTS_TXT = (
    "User-agent: *\n"
    "Allow: /\n"
    "Disallow: /dashboard/\n"
    "Disallow: /api/\n"
    "Disallow: /go/\n"
    "Disallow: /compare\n"
    "Disallow: /wishlist\n"
)


class SeoSettings(SingletonModel):
    """Singleton configuration for site-wide SEO, crawling, alerts, GSC, and CWV."""

    class AuditFrequency(models.TextChoices):
        DISABLED = "disabled", "معطل"
        DAILY = "daily", "يومي"
        WEEKLY = "weekly", "أسبوعي"
        MONTHLY = "monthly", "شهري"

    class SeverityChoice(models.TextChoices):
        CRITICAL = "critical", "حرج (Critical)"
        HIGH = "high", "عالي (High)"
        MEDIUM = "medium", "متوسط (Medium)"
        LOW = "low", "منخفض (Low)"

    public_base_url = models.URLField(
        "الرابط الأساسي العام للموقع",
        max_length=500,
        blank=True,
        default="https://rawnaq.sa",
        help_text="يُستخدم في بناء Canonical وSitemap وروابط الفحص الآلي.",
    )
    site_indexing_enabled = models.BooleanField(
        "السماح بفهرسة الموقع",
        default=True,
        help_text="عند تعطيله يتم تقييد الفهرسة عبر robots.txt وإطلاق تنبيه حرج.",
    )
    default_title_template = models.CharField(
        "قالب العنوان الافتراضي",
        max_length=200,
        blank=True,
        default="{title} | {store_name}",
    )
    homepage_seo_title = models.CharField("عنوان SEO للرئيسية", max_length=200, blank=True, default="")
    homepage_seo_description = models.TextField("وصف SEO للرئيسية", blank=True, default="")
    homepage_canonical_url = models.URLField("الرابط الأساسي للرئيسية", max_length=500, blank=True, default="")
    homepage_robots = models.CharField("توجيه روبوتات الرئيسية", max_length=60, blank=True, default="index, follow")

    robots_txt_content = models.TextField("محتوى robots.txt المخصص", blank=True, default=DEFAULT_ROBOTS_TXT)
    sitemap_enabled = models.BooleanField("تفعيل Sitemap الديناميكي", default=True)
    sitemap_include_products = models.BooleanField("تضمين المنتجات في Sitemap", default=True)
    sitemap_include_categories = models.BooleanField("تضمين التصنيفات في Sitemap", default=True)
    sitemap_include_brands = models.BooleanField("تضمين العلامات التجارية في Sitemap", default=True)
    sitemap_include_articles = models.BooleanField("تضمين المقالات في Sitemap", default=True)
    sitemap_include_pages = models.BooleanField("تضمين الصفحات الثابتة وصفحات الهبوط", default=True)

    affiliate_disclosure_required = models.BooleanField("إلزامية إفصاح التسويق بالعمولة", default=True)
    affiliate_disclosure_text = models.TextField(
        "نص الإفصاح الافتراضي",
        blank=True,
        default="قد يحتوي هذا الموقع على روابط تسويق بالعمولة؛ عند الشراء عبرها قد نحصل على عمولة دون أي تكلفة إضافية عليك. السعر والتوفر النهائيان لدى المتجر الشريك.",
    )

    auto_audit_frequency = models.CharField(
        "تكرار الفحص التلقائي المجدول",
        max_length=20,
        choices=AuditFrequency.choices,
        default=AuditFrequency.DAILY,
    )
    audit_on_product_change = models.BooleanField("فحص تلقائي عند إضافة أو تعديل منتج", default=True)
    audit_on_category_change = models.BooleanField("فحص تلقائي عند تعديل تصنيف", default=True)
    audit_on_article_publish = models.BooleanField("فحص تلقائي عند نشر مقال", default=True)
    audit_rate_limit_seconds = models.PositiveIntegerField("الحد الأدنى بين الفحوصات المكررة (ثانية)", default=60)
    crawl_request_delay_ms = models.PositiveIntegerField("التأخير بين طلبات الزحف (مللي ثانية)", default=100)
    max_pages_per_audit = models.PositiveIntegerField("الحد الأقصى للصفحات في الفحص الواحد", default=200)
    enable_playwright_csr_audit = models.BooleanField(
        "تفعيل فحص CSR عبر المتصفح عند التوفر",
        default=False,
    )

    notify_dashboard = models.BooleanField("إشعارات لوحة التحكم", default=True)
    notify_email_enabled = models.BooleanField("تفعيل إشعارات البريد الإلكتروني", default=False)
    notify_email_recipients = models.TextField("مستلمو تنبيهات البريد (مفصولة بفاصلة)", blank=True, default="")
    notify_telegram_enabled = models.BooleanField("تفعيل إشعارات تيليجرام", default=False)
    telegram_bot_token = models.CharField("رمز بوت تيليجرام (Bot Token)", max_length=255, blank=True, default="")
    telegram_chat_id = models.CharField("معرف قناة/محادثة تيليجرام (Chat ID)", max_length=120, blank=True, default="")
    notify_min_severity = models.CharField(
        "الحد الأدنى لمستوى الإشعار الخارجي",
        max_length=20,
        choices=SeverityChoice.choices,
        default=SeverityChoice.HIGH,
    )

    gsc_enabled = models.BooleanField("تفعيل ربط Google Search Console", default=False)
    gsc_site_url = models.CharField("خاصية الموقع في Search Console", max_length=500, blank=True, default="")
    gsc_credentials_json = models.TextField("بيانات اعتماد Service Account (JSON)", blank=True, default="")
    gsc_oauth_client_id = models.CharField("معرف عميل OAuth2 (اختياري)", max_length=255, blank=True, default="")
    gsc_oauth_client_secret = models.CharField("سر عميل OAuth2 (اختياري)", max_length=255, blank=True, default="")
    gsc_oauth_refresh_token = models.TextField("رمز تحديث OAuth2 (اختياري)", blank=True, default="")
    gsc_last_synced_at = models.DateTimeField("آخر مزامنة Search Console", null=True, blank=True)
    gsc_last_error = models.TextField("آخر رسالة حالة لربط Search Console", blank=True, default="")

    psi_enabled = models.BooleanField("تفعيل قياسات PageSpeed Insights / CrUX", default=False)
    psi_api_key = models.CharField("مفتاح PageSpeed Insights API", max_length=255, blank=True, default="")
    psi_last_synced_at = models.DateTimeField("آخر مزامنة Core Web Vitals", null=True, blank=True)

    updated_at = models.DateTimeField("آخر تحديث", auto_now=True)

    class Meta:
        verbose_name = "إعدادات نظام SEO"
        verbose_name_plural = "إعدادات نظام SEO"

    def clean(self) -> None:
        if self.audit_rate_limit_seconds < 5:
            raise ValidationError({"audit_rate_limit_seconds": "يجب ألا تقل مدة التهدئة عن 5 ثوانٍ."})
        if self.max_pages_per_audit < 1:
            raise ValidationError({"max_pages_per_audit": "يجب أن يكون الحد الأقصى للصفحات 1 على الأقل."})

    def __str__(self) -> str:
        return f"إعدادات SEO ({self.public_base_url or 'غير محدد'})"


class BlogArticle(models.Model):
    """Editorial beauty/buying guide article with full SEO metadata & affiliate compliance."""

    title = models.CharField("عنوان المقال بالعربية", max_length=220)
    title_en = models.CharField("عنوان المقال بالإنجليزية", max_length=220, blank=True, default="")
    slug = models.SlugField("المسار (Slug)", max_length=240, unique=True, allow_unicode=True)
    excerpt = models.TextField("ملخص المقال", blank=True, default="")
    content = models.TextField("محتوى المقال بالعربية")
    content_en = models.TextField("محتوى المقال بالإنجليزية", blank=True, default="")
    featured_image = models.CharField("صورة الغلاف (رابط أو مسار /assets/...)", max_length=500, blank=True, default="")
    featured_image_alt = models.CharField("النص البديل لصورة المقال", max_length=255, blank=True, default="")
    category = models.ForeignKey(
        "catalog.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="blog_articles",
        verbose_name="التصنيف المرتبط",
    )
    related_products = models.ManyToManyField(
        "catalog.Product",
        blank=True,
        related_name="related_articles",
        verbose_name="المنتجات المذكورة في المقال",
    )
    author_name = models.CharField("اسم الكاتب / المحرر", max_length=120, default="فريق تحرير رَوْنَق")
    is_published = models.BooleanField("منشور", default=False, db_index=True)
    published_at = models.DateTimeField("تاريخ النشر", null=True, blank=True, db_index=True)

    seo_title = models.CharField("عنوان SEO", max_length=200, blank=True, default="")
    seo_description = models.TextField("وصف SEO", blank=True, default="")
    canonical_url = models.URLField("الرابط الأساسي (Canonical)", max_length=500, blank=True, default="")
    robots_directive = models.CharField("توجيه الروبوتات", max_length=60, blank=True, default="index, follow")
    focus_keyword = models.CharField("الكلمة المفتاحية المستهدفة", max_length=120, blank=True, default="")
    has_affiliate_disclosure = models.BooleanField("يتضمن إفصاح التسويق بالعمولة", default=True)
    faqs = models.JSONField("الأسئلة الشائعة للمقال", default=list, blank=True)

    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    updated_at = models.DateTimeField("آخر تحديث", auto_now=True, db_index=True)

    class Meta:
        verbose_name = "مقال تحريري"
        verbose_name_plural = "المقالات والأدلة"
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["is_published", "-published_at"], name="seo_blog_pub_date_idx"),
        ]

    def save(self, *args, **kwargs) -> None:
        if not self.slug:
            self.slug = slugify(self.title_en or self.title, allow_unicode=True)
        if self.is_published and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title


class SeoScanRun(models.Model):
    """Execution history and task tracking for automated & manual SEO audits."""

    class TriggerType(models.TextChoices):
        MANUAL = "manual", "فحص يدوي"
        SCHEDULED_DAILY = "scheduled_daily", "جدولة يومية"
        SCHEDULED_WEEKLY = "scheduled_weekly", "جدولة أسبوعية"
        SCHEDULED_MONTHLY = "scheduled_monthly", "جدولة شهرية"
        PRODUCT_ADDED = "product_added", "إضافة منتج"
        PRODUCT_UPDATED = "product_updated", "تعديل منتج"
        CATEGORY_UPDATED = "category_updated", "تعديل تصنيف"
        ARTICLE_PUBLISHED = "article_published", "نشر مقال"
        SINGLE_URL = "single_url", "فحص رابط محدد"
        VERIFY_ALERT = "verify_alert", "تحقق من حل تنبيه"

    class Status(models.TextChoices):
        QUEUED = "queued", "في قائمة الانتظار"
        RUNNING = "running", "قيد التنفيذ"
        COMPLETED = "completed", "مكتمل"
        PARTIAL = "partial", "مكتمل جزئياً"
        FAILED = "failed", "فاشل"
        SKIPPED = "skipped", "تم التخطي (منع التكرار)"

    scan_key = models.CharField("مفتاح منع التكرار", max_length=64, db_index=True, blank=True, default="")
    trigger_type = models.CharField("سبب الفحص", max_length=32, choices=TriggerType.choices, default=TriggerType.MANUAL, db_index=True)
    status = models.CharField("حالة الفحص", max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True)
    celery_task_id = models.CharField("معرف مهمة الخلفية", max_length=120, blank=True, default="")
    target_scope = models.CharField("نطاق الفحص", max_length=40, default="full_site")
    target_url = models.CharField("الرابط المستهدف", max_length=500, blank=True, default="")
    started_at = models.DateTimeField("وقت البدء", default=timezone.now, db_index=True)
    finished_at = models.DateTimeField("وقت الانتهاء", null=True, blank=True)

    pages_scanned = models.PositiveIntegerField("الصفحات المفحوصة", default=0)
    pages_indexable = models.PositiveIntegerField("الصفحات القابلة للفهرسة", default=0)
    issues_found = models.PositiveIntegerField("إجمالي المشكلات", default=0)
    critical_count = models.PositiveIntegerField("مشكلات حرجة", default=0)
    high_count = models.PositiveIntegerField("مشكلات عالية", default=0)
    medium_count = models.PositiveIntegerField("مشكلات متوسطة", default=0)
    low_count = models.PositiveIntegerField("توصيات منخفضة", default=0)
    score = models.PositiveSmallIntegerField("درجة صحة SEO", default=0)

    render_mode = models.CharField("وضع فحص العرض", max_length=40, blank=True, default="ssr_initial_html")
    summary = models.JSONField("ملخص الفحص", default=dict, blank=True)
    error_message = models.TextField("تفاصيل الخطأ", blank=True, default="")
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="seo_scan_runs",
        verbose_name="بواسطة",
    )

    class Meta:
        verbose_name = "عملية فحص SEO"
        verbose_name_plural = "سجل عمليات فحص SEO"
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["scan_key", "status", "-started_at"], name="seo_scan_dedup_idx"),
        ]

    def __str__(self) -> str:
        return f"Scan #{self.pk} ({self.get_trigger_type_display()} — {self.get_status_display()})"


class SeoPageAuditResult(models.Model):
    """Per-page 20-point technical, on-page, structured data, and affiliate audit output."""

    class PageType(models.TextChoices):
        HOME = "home", "الرئيسية"
        PRODUCT = "product", "منتج"
        CATEGORY = "category", "تصنيف"
        BRAND = "brand", "علامة تجارية"
        ARTICLE = "article", "مقال"
        LANDING = "landing", "صفحة هبوط"
        STATIC = "static", "صفحة ثابتة"
        OTHER = "other", "أخرى"

    scan_run = models.ForeignKey(SeoScanRun, on_delete=models.CASCADE, related_name="page_results")
    url_path = models.CharField("المسار", max_length=500, db_index=True)
    full_url = models.CharField("الرابط الكامل", max_length=700)
    page_type = models.CharField("نوع الصفحة", max_length=30, choices=PageType.choices, default=PageType.OTHER, db_index=True)
    object_id = models.CharField("معرف الكائن", max_length=64, blank=True, default="")

    http_status = models.PositiveSmallIntegerField("حالة HTTP", default=0, db_index=True)
    redirect_chain = models.JSONField("سلسلة التحويلات", default=list, blank=True)
    redirect_hops = models.PositiveSmallIntegerField("عدد قفزات التحويل", default=0)
    response_time_ms = models.PositiveIntegerField("زمن الاستجابة (ms)", default=0)
    html_bytes = models.PositiveIntegerField("حجم HTML (بايت)", default=0)
    render_mode = models.CharField("آلية الفحص", max_length=40, default="ssr_initial_html")

    title = models.CharField("عنوان الصفحة", max_length=300, blank=True, default="")
    title_length = models.PositiveSmallIntegerField("طول العنوان", default=0)
    meta_description = models.TextField("وصف Meta", blank=True, default="")
    meta_description_length = models.PositiveSmallIntegerField("طول الوصف", default=0)
    canonical_url = models.CharField("Canonical المستخرج", max_length=700, blank=True, default="")
    canonical_valid = models.BooleanField("صحة Canonical", default=False)
    canonical_issue = models.CharField("ملاحظة Canonical", max_length=255, blank=True, default="")

    robots_meta = models.CharField("وسم Robots", max_length=120, blank=True, default="")
    x_robots_tag = models.CharField("ترويسة X-Robots-Tag", max_length=120, blank=True, default="")
    is_indexable = models.BooleanField("قابلة للفهرسة", default=True, db_index=True)

    h1_count = models.PositiveSmallIntegerField("عدد H1", default=0)
    h1_texts = models.JSONField("نصوص H1", default=list, blank=True)
    heading_hierarchy_valid = models.BooleanField("سلامة تسلسل العناوين", default=True)
    heading_outline = models.JSONField("هيكل العناوين", default=list, blank=True)

    word_count = models.PositiveIntegerField("عدد الكلمات", default=0)
    content_hash = models.CharField("بصمة المحتوى", max_length=64, blank=True, default="", db_index=True)
    is_thin_content = models.BooleanField("محتوى ضعيف", default=False, db_index=True)
    is_duplicate_content = models.BooleanField("محتوى مكرر", default=False, db_index=True)

    images_total = models.PositiveIntegerField("إجمالي الصور", default=0)
    images_missing_alt = models.PositiveIntegerField("صور بلا Alt", default=0)
    large_images_count = models.PositiveIntegerField("صور كبيرة الحجم", default=0)

    internal_links_count = models.PositiveIntegerField("عدد الروابط الداخلية", default=0)
    broken_links_count = models.PositiveIntegerField("عدد الروابط المعطلة", default=0)
    broken_links = models.JSONField("تفاصيل الروابط المعطلة", default=list, blank=True)

    affiliate_links_count = models.PositiveIntegerField("روابط الأفلييت", default=0)
    affiliate_links_missing_sponsored = models.PositiveIntegerField("روابط بلا rel=sponsored", default=0)
    has_affiliate_disclosure = models.BooleanField("وجود إفصاح العمولة", default=False)
    has_breadcrumbs = models.BooleanField("وجود Breadcrumbs", default=False)

    structured_data_valid = models.BooleanField("صحة Structured Data", default=True)
    structured_data_types = models.JSONField("أنواع Schema المكتشفة", default=list, blank=True)
    structured_data_errors = models.JSONField("أخطاء البيانات المنظمة", default=list, blank=True)
    mobile_viewport_ok = models.BooleanField("توافق عرض الجوال", default=True)

    seo_score = models.PositiveSmallIntegerField("تقييم الصفحة", default=100)
    raw_checks = models.JSONField("تفاصيل الفحص والقيود", default=dict, blank=True)
    audited_at = models.DateTimeField("تاريخ الفحص", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "نتيجة فحص صفحة"
        verbose_name_plural = "نتائج فحص الصفحات"
        ordering = ["-audited_at", "url_path"]
        indexes = [
            models.Index(fields=["scan_run", "page_type"], name="seo_page_scan_type_idx"),
            models.Index(fields=["url_path", "-audited_at"], name="seo_page_path_time_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.url_path} ({self.http_status}) — {self.seo_score}/100"


class SeoAlert(models.Model):
    """Smart SEO Alert with strict verification-before-resolve lifecycle."""

    class Severity(models.TextChoices):
        CRITICAL = "critical", "حرج (Critical)"
        HIGH = "high", "عالي (High)"
        MEDIUM = "medium", "متوسط (Medium)"
        LOW = "low", "منخفض (Low)"

    class Status(models.TextChoices):
        NEW = "new", "جديد (New)"
        IN_PROGRESS = "in_progress", "قيد المعالجة (In Progress)"
        RESOLVED = "resolved", "تم الحل (Resolved)"
        IGNORED = "ignored", "متجاهل (Ignored)"
        NEEDS_MANUAL_REVIEW = "needs_manual_review", "يحتاج مراجعة يدوية (Needs Manual Review)"

    fingerprint = models.CharField("بصمة التنبيه", max_length=64, db_index=True)
    rule_code = models.CharField("رمز القاعدة", max_length=80, db_index=True)
    title = models.CharField("اسم المشكلة", max_length=255)
    issue_type = models.CharField("نوع المشكلة", max_length=80, db_index=True)
    severity = models.CharField("مستوى الخطورة", max_length=20, choices=Severity.choices, db_index=True)
    status = models.CharField("حالة المعالجة", max_length=30, choices=Status.choices, default=Status.NEW, db_index=True)

    affected_url = models.CharField("رابط الصفحة المتأثرة", max_length=500, db_index=True)
    page_type = models.CharField("نوع الصفحة", max_length=30, blank=True, default="other", db_index=True)
    description = models.TextField("وصف المشكلة")
    cause = models.TextField("سبب المشكلة")
    seo_impact = models.TextField("التأثير المحتمل على SEO")
    suggested_fix = models.TextField("الحل المقترح")
    affected_components = models.JSONField("الملفات أو المكونات المتأثرة", default=list, blank=True)
    evidence = models.JSONField("أدلة الفحص المرصودة", default=dict, blank=True)

    detected_at = models.DateTimeField("تاريخ ووقت الاكتشاف", default=timezone.now, db_index=True)
    last_seen_at = models.DateTimeField("آخر رصد", default=timezone.now)
    resolved_at = models.DateTimeField("وقت الحل المؤكد", null=True, blank=True)
    last_scan_run = models.ForeignKey(
        SeoScanRun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alerts_seen",
    )
    resolved_by_scan = models.ForeignKey(
        SeoScanRun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alerts_resolved",
    )
    resolution_note = models.TextField("ملاحظات المعالجة", blank=True, default="")

    class Meta:
        verbose_name = "تنبيه SEO"
        verbose_name_plural = "تنبيهات SEO"
        ordering = ["-detected_at"]
        indexes = [
            models.Index(fields=["severity", "status", "-detected_at"], name="seo_alert_sev_stat_idx"),
            models.Index(fields=["fingerprint", "status"], name="seo_alert_fp_stat_idx"),
        ]

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.title} ({self.affected_url})"


class SeoNotification(models.Model):
    """Dashboard Notifications Center entry for SEO alerts, scans, and recommendations."""

    class NotificationType(models.TextChoices):
        ALERT_NEW = "alert_new", "تنبيه جديد"
        ALERT_CRITICAL = "alert_critical", "تنبيه حرج"
        ALERT_RESOLVED = "alert_resolved", "مشكلة محلولة"
        SCAN_COMPLETED = "scan_completed", "نتيجة فحص"
        RECOMMENDATION_NEW = "recommendation_new", "توصية جديدة"

    alert = models.ForeignKey(SeoAlert, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")
    scan_run = models.ForeignKey(SeoScanRun, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications")
    title = models.CharField("العنوان", max_length=255)
    message = models.TextField("الرسالة")
    notification_type = models.CharField("نوع الإشعار", max_length=30, choices=NotificationType.choices, db_index=True)
    severity = models.CharField("الخطورة", max_length=20, default="medium", db_index=True)
    page_type = models.CharField("نوع الصفحة", max_length=30, blank=True, default="", db_index=True)
    status_snapshot = models.CharField("حالة المشكلة", max_length=30, blank=True, default="", db_index=True)
    is_read = models.BooleanField("مقروء", default=False, db_index=True)
    read_at = models.DateTimeField("تاريخ القراءة", null=True, blank=True)
    channels_dispatched = models.JSONField("قنوات الإرسال", default=list, blank=True)
    created_at = models.DateTimeField("وقت الإشعار", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "إشعار SEO"
        verbose_name_plural = "مركز إشعارات SEO"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_read", "severity", "-created_at"], name="seo_notif_read_sev_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({'مقروء' if self.is_read else 'غير مقروء'})"


class SeoRecommendation(models.Model):
    """Actionable recommendation with admin preview, edit-before-apply, apply, and reject workflow."""

    class Priority(models.TextChoices):
        CRITICAL = "critical", "حرج"
        HIGH = "high", "عالي"
        MEDIUM = "medium", "متوسط"
        LOW = "low", "منخفض"

    class Status(models.TextChoices):
        PENDING = "pending", "بانتظار المراجعة"
        APPLIED = "applied", "تم التطبيق"
        REJECTED = "rejected", "مرفوض"
        NEEDS_REVIEW = "needs_review", "يحتاج مراجعة بشرية"

    alert = models.ForeignKey(SeoAlert, on_delete=models.SET_NULL, null=True, blank=True, related_name="recommendations")
    recommendation_type = models.CharField("نوع التوصية", max_length=80, db_index=True)
    target_type = models.CharField("نوع الهدف", max_length=30, db_index=True)
    target_id = models.CharField("معرف الهدف", max_length=64, blank=True, default="")
    affected_url = models.CharField("الرابط المتأثر", max_length=500)

    problem_summary = models.TextField("المشكلة")
    recommendation_text = models.TextField("التوصية")
    reason = models.TextField("سبب التوصية")
    priority = models.CharField("الأولوية", max_length=20, choices=Priority.choices, default=Priority.MEDIUM, db_index=True)
    expected_impact = models.TextField("التأثير المتوقع")
    how_to_apply = models.TextField("طريقة التطبيق")

    proposed_changes = models.JSONField("التعديلات المقترحة", default=dict, blank=True)
    edited_changes = models.JSONField("التعديلات المعدّلة قبل التطبيق", default=dict, blank=True)
    status = models.CharField("الحالة", max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    rejection_reason = models.TextField("سبب الرفض", blank=True, default="")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_seo_recommendations",
    )
    applied_at = models.DateTimeField("تاريخ التطبيق", null=True, blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "توصية SEO"
        verbose_name_plural = "توصيات SEO الذكية"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority", "-created_at"], name="seo_rec_stat_prio_idx"),
        ]

    def __str__(self) -> str:
        return f"[{self.priority}] {self.recommendation_type} — {self.affected_url}"


class SeoOverviewSnapshot(models.Model):
    """Historical snapshot of genuine SEO metrics for time-series evolution charts."""

    scan_run = models.OneToOneField(SeoScanRun, on_delete=models.SET_NULL, null=True, blank=True, related_name="snapshot")
    recorded_at = models.DateTimeField("تاريخ اللقطة", default=timezone.now, db_index=True)

    total_indexable_pages = models.PositiveIntegerField(default=0)
    total_products = models.PositiveIntegerField(default=0)
    total_categories = models.PositiveIntegerField(default=0)
    total_articles = models.PositiveIntegerField(default=0)

    missing_title_count = models.PositiveIntegerField(default=0)
    missing_description_count = models.PositiveIntegerField(default=0)
    canonical_issues_count = models.PositiveIntegerField(default=0)
    duplicate_content_count = models.PositiveIntegerField(default=0)
    structured_data_errors_count = models.PositiveIntegerField(default=0)
    broken_links_count = models.PositiveIntegerField(default=0)
    missing_h1_count = models.PositiveIntegerField(default=0)
    images_missing_alt_count = models.PositiveIntegerField(default=0)
    thin_content_count = models.PositiveIntegerField(default=0)

    sitemap_ok = models.BooleanField(default=False)
    robots_ok = models.BooleanField(default=False)
    gsc_connected = models.BooleanField(default=False)
    avg_seo_score = models.FloatField(default=0.0)

    class Meta:
        verbose_name = "لقطة تطور SEO"
        verbose_name_plural = "لقطات تطور SEO"
        ordering = ["-recorded_at"]

    def __str__(self) -> str:
        return f"Snapshot {self.recorded_at:%Y-%m-%d %H:%M} (score={self.avg_seo_score:.1f})"


class SearchConsoleMetric(models.Model):
    """Real Google Search Console daily page/device/country analytics (never fabricated)."""

    date = models.DateField("التاريخ", db_index=True)
    page_url = models.CharField("رابط الصفحة", max_length=500, blank=True, default="", db_index=True)
    device = models.CharField("الجهاز", max_length=20, blank=True, default="ALL", db_index=True)
    country = models.CharField("الدولة", max_length=10, blank=True, default="ALL", db_index=True)
    clicks = models.PositiveIntegerField("النقرات", default=0)
    impressions = models.PositiveIntegerField("مرات الظهور", default=0)
    ctr = models.FloatField("نسبة النقر CTR", default=0.0)
    position = models.FloatField("متوسط الترتيب", default=0.0)
    synced_at = models.DateTimeField("تاريخ المزامنة", auto_now=True)

    class Meta:
        verbose_name = "مؤشر Search Console"
        verbose_name_plural = "مؤشرات Search Console"
        ordering = ["-date", "-clicks"]
        unique_together = ("date", "page_url", "device", "country")
        indexes = [
            models.Index(fields=["date", "page_url"], name="seo_gsc_date_page_idx"),
        ]


class SearchConsoleQueryMetric(models.Model):
    """Real Google Search Console search queries performance."""

    date = models.DateField("التاريخ", db_index=True)
    query = models.CharField("الكلمة المفتاحية", max_length=300, db_index=True)
    page_url = models.CharField("الصفحة", max_length=500, blank=True, default="", db_index=True)
    clicks = models.PositiveIntegerField("النقرات", default=0)
    impressions = models.PositiveIntegerField("مرات الظهور", default=0)
    ctr = models.FloatField("نسبة النقر CTR", default=0.0)
    position = models.FloatField("متوسط الترتيب", default=0.0)
    synced_at = models.DateTimeField("تاريخ المزامنة", auto_now=True)

    class Meta:
        verbose_name = "كلمة مفتاحية Search Console"
        verbose_name_plural = "الكلمات المفتاحية في Search Console"
        ordering = ["-date", "-impressions"]
        unique_together = ("date", "query", "page_url")


class UrlInspectionRecord(models.Model):
    """Google Search Console URL Inspection API status — strictly separated from internal crawl."""

    inspected_url = models.CharField("الرابط المفحوص", max_length=500, unique=True)
    verdict = models.CharField("حكم الفهرسة من Google", max_length=50, blank=True, default="")
    coverage_state = models.CharField("حالة التغطية", max_length=200, blank=True, default="")
    indexing_state = models.CharField("حالة الفهرسة", max_length=100, blank=True, default="")
    last_crawl_time = models.DateTimeField("آخر زحف من Google", null=True, blank=True)
    google_canonical = models.CharField("Canonical المختار من Google", max_length=500, blank=True, default="")
    user_canonical = models.CharField("Canonical المعلن", max_length=500, blank=True, default="")
    mobile_usability_verdict = models.CharField("توافق الجوال في Google", max_length=50, blank=True, default="")
    rich_results_verdict = models.CharField("النتائج المنسقة", max_length=50, blank=True, default="")
    raw_payload = models.JSONField("الاستجابة الكاملة", default=dict, blank=True)
    inspected_at = models.DateTimeField("تاريخ الفحص", auto_now=True)

    class Meta:
        verbose_name = "فحص فهرسة Google URL Inspection"
        verbose_name_plural = "سجلات URL Inspection من Google"
        ordering = ["-inspected_at"]


class CoreWebVitalsRecord(models.Model):
    """Core Web Vitals measurements separating Lighthouse Lab Data from CrUX Field Data."""

    class Strategy(models.TextChoices):
        MOBILE = "mobile", "الجوال (Mobile)"
        DESKTOP = "desktop", "سطح المكتب (Desktop)"

    class DataSource(models.TextChoices):
        PSI_LAB = "psi_lab", "Lighthouse Lab Data (PageSpeed Insights)"
        CRUX_FIELD = "crux_field", "Field Data (Chrome UX Report)"

    class VitalStatus(models.TextChoices):
        GOOD = "good", "جيد (Good)"
        NEEDS_IMPROVEMENT = "needs_improvement", "يحتاج تحسين"
        POOR = "poor", "ضعيف (Poor)"
        UNAVAILABLE = "unavailable", "غير متاح"

    url = models.CharField("رابط الصفحة", max_length=500, db_index=True)
    page_type = models.CharField("نوع الصفحة", max_length=30, default="other", db_index=True)
    strategy = models.CharField("المنصة", max_length=20, choices=Strategy.choices, default=Strategy.MOBILE, db_index=True)
    data_source = models.CharField("مصدر البيانات", max_length=20, choices=DataSource.choices, db_index=True)

    lcp_ms = models.FloatField("LCP (ms)", null=True, blank=True)
    inp_ms = models.FloatField("INP (ms)", null=True, blank=True)
    cls = models.FloatField("CLS", null=True, blank=True)
    fcp_ms = models.FloatField("FCP (ms)", null=True, blank=True)
    ttfb_ms = models.FloatField("TTFB (ms)", null=True, blank=True)
    performance_score = models.PositiveSmallIntegerField("درجة الأداء", null=True, blank=True)
    status = models.CharField("التقييم", max_length=24, choices=VitalStatus.choices, default=VitalStatus.UNAVAILABLE)
    raw_metrics = models.JSONField("تفاصيل المقاييس", default=dict, blank=True)
    measured_at = models.DateTimeField("تاريخ القياس", default=timezone.now, db_index=True)

    class Meta:
        verbose_name = "سجل Core Web Vitals"
        verbose_name_plural = "قياسات Core Web Vitals"
        ordering = ["-measured_at"]
        indexes = [
            models.Index(fields=["url", "strategy", "data_source", "-measured_at"], name="seo_cwv_lookup_idx"),
        ]
