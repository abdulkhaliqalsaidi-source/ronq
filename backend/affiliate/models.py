import hashlib

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone
from urllib.parse import urlsplit
from .storage import affiliate_feed_storage


class AffiliateStore(models.Model):
    class Network(models.TextChoices):
        ADMITAD = "admitad", "Admitad"
        ARABCLICKS = "arabclicks", "ArabClicks"
        AMAZON_ASSOCIATES = "amazon_associates", "Amazon Associates"
        DIRECT = "direct", "برنامج مباشر"
        OTHER = "other", "أخرى"

    name = models.CharField("اسم العرض", max_length=150)
    slug = models.SlugField("المعرف", max_length=170, unique=True)
    merchant_key = models.CharField("مفتاح المتجر التجاري", max_length=100, db_index=True)
    network = models.CharField("الشبكة", max_length=40, choices=Network.choices)
    external_store_id = models.CharField("معرف المتجر الخارجي", max_length=150, blank=True)
    logo = models.ImageField("الشعار", upload_to="affiliate/stores/", blank=True)
    website_url = models.URLField("الموقع الرسمي", max_length=500)
    allowed_domains = models.JSONField(
        "نطاقات التحويل الموثوقة", default=list, blank=True,
        help_text="قائمة أسماء نطاقات دقيقة. يُضاف نطاق الموقع الرسمي تلقائياً.",
    )
    price_freshness_hours = models.PositiveSmallIntegerField("مدة حداثة السعر بالساعات", default=24)
    is_active = models.BooleanField("نشط", default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "network"]
        constraints = [
            models.CheckConstraint(check=Q(price_freshness_hours__gte=1), name="aff_store_fresh_gt0"),
            models.UniqueConstraint(
                fields=["network", "external_store_id"],
                condition=~Q(external_store_id=""),
                name="aff_store_net_ext_uniq",
            ),
        ]

    def clean(self):
        domains = self.allowed_domains or []
        if not isinstance(domains, list) or any(not isinstance(item, str) or not item.strip() for item in domains):
            raise ValidationError({"allowed_domains": "أدخل قائمة بأسماء نطاقات صالحة."})
        if self.price_freshness_hours < 1:
            raise ValidationError({"price_freshness_hours": "يجب أن تكون مدة حداثة السعر ساعة واحدة على الأقل."})
        for item in domains:
            host = item.strip().lower().rstrip(".")
            if "/" in host or ":" in host or "@" in host or "*" in host:
                raise ValidationError({"allowed_domains": "استخدم اسم نطاق دقيقاً دون مسار أو wildcard."})
        try:
            parts = urlsplit(self.website_url or "")
            safe_website = parts.scheme == "https" and bool(parts.hostname) and not parts.username and not parts.password and parts.port in (None, 443)
        except ValueError:
            safe_website = False
        if not safe_website:
            raise ValidationError({"website_url": "يجب أن يكون رابط الموقع الرسمي HTTPS."})

    def trusted_hosts(self):
        official_host = (urlsplit(self.website_url).hostname or "").lower().rstrip(".")
        return {official_host, *(domain.strip().lower().rstrip(".") for domain in (self.allowed_domains or []))} - {""}

    def __str__(self):
        return f"{self.name} ({self.get_network_display()})"


class ProductOffer(models.Model):
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, related_name="affiliate_offers")
    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, null=True, blank=True,
        related_name="affiliate_offers",
    )
    store = models.ForeignKey(AffiliateStore, on_delete=models.PROTECT, related_name="offers")
    affiliate_url = models.TextField("رابط التتبع")
    price_sar = models.DecimalField("السعر بالريال", max_digits=12, decimal_places=2)
    original_price_sar = models.DecimalField(
        "السعر السابق", max_digits=12, decimal_places=2, null=True, blank=True,
    )
    coupon_code = models.CharField("كود الخصم", max_length=100, blank=True)
    coupon_description = models.TextField("تفاصيل الكوبون", blank=True)
    external_sku = models.CharField("SKU خارجي", max_length=150, blank=True, db_index=True)
    asin = models.CharField("ASIN", max_length=50, blank=True, db_index=True)
    external_offer_id = models.CharField("معرف العرض الخارجي", max_length=150, blank=True)
    offer_identity = models.CharField(max_length=64, editable=False, blank=True, db_index=True)
    in_stock = models.BooleanField("متوفر", null=True, blank=True)
    is_active = models.BooleanField("نشط", default=True, db_index=True)
    last_synced_at = models.DateTimeField("آخر مزامنة ناجحة", null=True, blank=True)
    price_updated_at = models.DateTimeField("آخر تغير للسعر", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["price_sar", "id"]
        permissions = [("view_affiliate_analytics", "Can view affiliate analytics")]
        indexes = [
            models.Index(fields=["product", "is_active", "price_sar"], name="aff_offer_product_price_idx"),
            models.Index(fields=["store", "is_active"], name="aff_offer_store_active_idx"),
            models.Index(fields=["last_synced_at"], name="aff_offer_synced_idx"),
        ]
        constraints = [
            models.CheckConstraint(check=Q(price_sar__gte=0), name="aff_offer_price_nonnegative"),
            models.CheckConstraint(
                check=Q(original_price_sar__isnull=True) | Q(original_price_sar__gte=0),
                name="aff_offer_original_nonnegative",
            ),
            models.UniqueConstraint(
                fields=["product", "store", "offer_identity"],
                condition=Q(variant__isnull=True, is_active=True) & ~Q(offer_identity=""),
                name="aff_offer_prod_key_uniq",
            ),
            models.UniqueConstraint(
                fields=["product", "variant", "store", "offer_identity"],
                condition=Q(variant__isnull=False, is_active=True) & ~Q(offer_identity=""),
                name="aff_offer_var_key_uniq",
            ),
        ]

    def clean(self):
        errors = {}
        if self.variant_id and self.product_id and self.variant.product_id != self.product_id:
            errors["variant"] = "يجب أن يكون المتغير تابعاً للمنتج المحدد."
        try:
            parts = urlsplit((self.affiliate_url or "").strip())
            safe_url = parts.scheme == "https" and bool(parts.hostname) and not parts.username and not parts.password and parts.port in (None, 443)
        except ValueError:
            parts = None
            safe_url = False
        if not safe_url:
            errors["affiliate_url"] = "يجب أن يكون رابط العرض HTTPS صالحاً دون بيانات دخول أو منفذ غير آمن."
        elif self.store_id and parts.hostname.lower().rstrip(".") not in self.store.trusted_hosts():
            errors["affiliate_url"] = "نطاق الرابط غير موجود في قائمة النطاقات الموثوقة للمتجر."
        if errors:
            raise ValidationError(errors)

    @property
    def freshness_anchor(self):
        return self.last_synced_at or self.updated_at or self.created_at

    def is_stale(self, *, now=None):
        now = now or timezone.now()
        anchor = self.freshness_anchor
        if not anchor:
            return True
        age = now - anchor
        return age.total_seconds() > self.store.price_freshness_hours * 3600

    def save(self, *args, **kwargs):
        now = timezone.now()
        price_changed = False
        if self.pk:
            previous = type(self).objects.filter(pk=self.pk).values("price_sar").first()
            price_changed = bool(previous and previous["price_sar"] != self.price_sar)
        elif self.price_updated_at is None:
            self.price_updated_at = now
        if price_changed:
            self.price_updated_at = now
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"price_updated_at"}
        identity_source = self.external_offer_id or self.affiliate_url
        if self.product_id and self.store_id and identity_source:
            source = f"{self.product_id}:{self.variant_id or 0}:{self.store_id}:{identity_source}"
            self.offer_identity = hashlib.sha256(source.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product} — {self.store}: {self.price_sar} SAR"


class ClickLog(models.Model):
    offer = models.ForeignKey(ProductOffer, on_delete=models.PROTECT, related_name="clicks")
    clicked_at = models.DateTimeField(default=timezone.now, db_index=True)
    referrer = models.CharField(max_length=2048, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    ip_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["-clicked_at"]
        indexes = [models.Index(fields=["offer", "clicked_at"], name="aff_click_offer_time_idx")]

    def __str__(self):
        return f"Click {self.offer_id} at {self.clicked_at:%Y-%m-%d %H:%M}"


class FeedSource(models.Model):
    class Format(models.TextChoices):
        CSV = "csv", "CSV"
        XML = "xml", "XML"
        JSON = "json", "JSON"

    store = models.ForeignKey(AffiliateStore, on_delete=models.PROTECT, related_name="feeds")
    name = models.CharField(max_length=150)
    format = models.CharField(max_length=8, choices=Format.choices)
    file = models.FileField(upload_to="", storage=affiliate_feed_storage, blank=True)
    source_url = models.URLField(max_length=1000, blank=True)
    field_mapping = models.JSONField(default=dict, blank=True)
    auto_create_products = models.BooleanField(default=False)
    convert_usd_to_sar = models.BooleanField("تحويل USD إلى SAR", default=False)
    default_category = models.ForeignKey(
        "catalog.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="affiliate_feeds",
    )
    enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        permissions = [("manage_feeds", "Can manage affiliate feeds")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        has_file = bool(self.file and getattr(self.file, "name", ""))
        has_url = bool((self.source_url or "").strip())
        if not has_file and not has_url:
            raise ValidationError({"file": "أرفق ملف المصدر أو أدخل رابط التغذية (HTTPS)."})
        if has_url:
            from .services import validate_remote_feed_url

            validate_remote_feed_url(self.source_url)

    def __str__(self):
        return self.name


class FeedSyncRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "قيد التنفيذ"
        SUCCEEDED = "succeeded", "ناجحة"
        FAILED = "failed", "فاشلة"
        DRY_RUN = "dry_run", "معاينة"

    source = models.ForeignKey(FeedSource, on_delete=models.PROTECT, related_name="runs")
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.RUNNING)
    records_read = models.PositiveIntegerField(default=0)
    records_valid = models.PositiveIntegerField(default=0)
    products_created = models.PositiveIntegerField(default=0)
    products_updated = models.PositiveIntegerField(default=0)
    offers_created = models.PositiveIntegerField(default=0)
    offers_updated = models.PositiveIntegerField(default=0)
    offers_deactivated = models.PositiveIntegerField(default=0)
    records_rejected = models.PositiveIntegerField(default=0)
    error_summary = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.source.name} — {self.get_status_display()}"
