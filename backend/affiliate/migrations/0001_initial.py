import django.db.models.deletion
import django.utils.timezone
import affiliate.storage
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [("catalog", "0005_category_icon_name")]

    operations = [
        migrations.CreateModel(
            name="AffiliateStore",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150, verbose_name="اسم العرض")),
                ("slug", models.SlugField(max_length=170, unique=True, verbose_name="المعرف")),
                ("merchant_key", models.CharField(db_index=True, max_length=100, verbose_name="مفتاح المتجر التجاري")),
                ("network", models.CharField(choices=[("admitad", "Admitad"), ("arabclicks", "ArabClicks"), ("amazon_associates", "Amazon Associates"), ("direct", "برنامج مباشر"), ("other", "أخرى")], max_length=40, verbose_name="الشبكة")),
                ("external_store_id", models.CharField(blank=True, max_length=150, verbose_name="معرف المتجر الخارجي")),
                ("logo", models.ImageField(blank=True, upload_to="affiliate/stores/", verbose_name="الشعار")),
                ("website_url", models.URLField(max_length=500, verbose_name="الموقع الرسمي")),
                ("allowed_domains", models.JSONField(blank=True, default=list, help_text="قائمة أسماء نطاقات دقيقة. يُضاف نطاق الموقع الرسمي تلقائياً.", verbose_name="نطاقات التحويل الموثوقة")),
                ("price_freshness_hours", models.PositiveSmallIntegerField(default=24, verbose_name="مدة حداثة السعر بالساعات")),
                ("is_active", models.BooleanField(db_index=True, default=True, verbose_name="نشط")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["name", "network"]},
        ),
        migrations.CreateModel(
            name="FeedSource",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150)),
                ("format", models.CharField(choices=[("csv", "CSV"), ("xml", "XML")], max_length=8)),
                ("file", models.FileField(storage=affiliate.storage.AffiliateFeedStorage(), upload_to="")),
                ("field_mapping", models.JSONField(blank=True, default=dict)),
                ("enabled", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="feeds", to="affiliate.affiliatestore")),
            ],
            options={"ordering": ["name"], "permissions": [("manage_feeds", "Can manage affiliate feeds")]},
        ),
        migrations.CreateModel(
            name="ProductOffer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("affiliate_url", models.TextField(verbose_name="رابط التتبع")),
                ("price_sar", models.DecimalField(decimal_places=2, max_digits=12, verbose_name="السعر بالريال")),
                ("original_price_sar", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name="السعر السابق")),
                ("coupon_code", models.CharField(blank=True, max_length=100, verbose_name="كود الخصم")),
                ("coupon_description", models.TextField(blank=True, verbose_name="تفاصيل الكوبون")),
                ("external_sku", models.CharField(blank=True, db_index=True, max_length=150, verbose_name="SKU خارجي")),
                ("asin", models.CharField(blank=True, db_index=True, max_length=50, verbose_name="ASIN")),
                ("external_offer_id", models.CharField(blank=True, max_length=150, verbose_name="معرف العرض الخارجي")),
                ("offer_identity", models.CharField(blank=True, db_index=True, editable=False, max_length=64)),
                ("in_stock", models.BooleanField(blank=True, null=True, verbose_name="متوفر")),
                ("is_active", models.BooleanField(db_index=True, default=True, verbose_name="نشط")),
                ("last_synced_at", models.DateTimeField(blank=True, null=True, verbose_name="آخر مزامنة ناجحة")),
                ("price_updated_at", models.DateTimeField(blank=True, null=True, verbose_name="آخر تغير للسعر")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="affiliate_offers", to="catalog.product")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offers", to="affiliate.affiliatestore")),
                ("variant", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="affiliate_offers", to="catalog.productvariant")),
            ],
            options={
                "ordering": ["price_sar", "id"],
                "permissions": [("view_affiliate_analytics", "Can view affiliate analytics")],
            },
        ),
        migrations.CreateModel(
            name="ClickLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("clicked_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("referrer", models.CharField(blank=True, max_length=2048)),
                ("user_agent", models.CharField(blank=True, max_length=512)),
                ("ip_hash", models.CharField(blank=True, max_length=64)),
                ("offer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="clicks", to="affiliate.productoffer")),
            ],
            options={"ordering": ["-clicked_at"]},
        ),
        migrations.CreateModel(
            name="FeedSyncRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("started_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("status", models.CharField(choices=[("running", "قيد التنفيذ"), ("succeeded", "ناجحة"), ("failed", "فاشلة"), ("dry_run", "معاينة")], default="running", max_length=16)),
                ("records_read", models.PositiveIntegerField(default=0)),
                ("records_valid", models.PositiveIntegerField(default=0)),
                ("offers_created", models.PositiveIntegerField(default=0)),
                ("offers_updated", models.PositiveIntegerField(default=0)),
                ("offers_deactivated", models.PositiveIntegerField(default=0)),
                ("records_rejected", models.PositiveIntegerField(default=0)),
                ("error_summary", models.CharField(blank=True, max_length=500)),
                ("source", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="runs", to="affiliate.feedsource")),
            ],
            options={"ordering": ["-started_at"]},
        ),
        migrations.AddConstraint(
            model_name="affiliatestore",
            constraint=models.CheckConstraint(check=models.Q(("price_freshness_hours__gte", 1)), name="aff_store_fresh_gt0"),
        ),
        migrations.AddConstraint(
            model_name="affiliatestore",
            constraint=models.UniqueConstraint(condition=~models.Q(("external_store_id", "")), fields=("network", "external_store_id"), name="aff_store_net_ext_uniq"),
        ),
        migrations.AddIndex(
            model_name="productoffer",
            index=models.Index(fields=["product", "is_active", "price_sar"], name="aff_offer_product_price_idx"),
        ),
        migrations.AddIndex(
            model_name="productoffer",
            index=models.Index(fields=["store", "is_active"], name="aff_offer_store_active_idx"),
        ),
        migrations.AddIndex(
            model_name="productoffer",
            index=models.Index(fields=["last_synced_at"], name="aff_offer_synced_idx"),
        ),
        migrations.AddConstraint(
            model_name="productoffer",
            constraint=models.CheckConstraint(check=models.Q(("price_sar__gte", 0)), name="aff_offer_price_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="productoffer",
            constraint=models.CheckConstraint(check=models.Q(("original_price_sar__isnull", True), ("original_price_sar__gte", 0), _connector="OR"), name="aff_offer_original_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="productoffer",
            constraint=models.UniqueConstraint(condition=models.Q(("variant__isnull", True), ("is_active", True)) & ~models.Q(("offer_identity", "")), fields=("product", "store", "offer_identity"), name="aff_offer_prod_key_uniq"),
        ),
        migrations.AddConstraint(
            model_name="productoffer",
            constraint=models.UniqueConstraint(condition=models.Q(("variant__isnull", False), ("is_active", True)) & ~models.Q(("offer_identity", "")), fields=("product", "variant", "store", "offer_identity"), name="aff_offer_var_key_uniq"),
        ),
        migrations.AddIndex(
            model_name="clicklog",
            index=models.Index(fields=["offer", "clicked_at"], name="aff_click_offer_time_idx"),
        ),
    ]
