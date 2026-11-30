import hashlib

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from catalog.models import Brand, Category, Product, ProductVariant
from .models import AffiliateStore, ClickLog, FeedSource, FeedSyncRun, ProductOffer
from .services import NORMALIZED_FIELDS, safe_image_url, validate_remote_feed_url


class PublicAffiliateStoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = AffiliateStore
        fields = ["id", "name", "slug", "merchant_key", "network", "logo", "website_url"]


class ProductOfferSerializer(serializers.ModelSerializer):
    store = PublicAffiliateStoreSerializer(read_only=True)
    redirect_url = serializers.SerializerMethodField()
    is_stale = serializers.SerializerMethodField()
    variant_title = serializers.CharField(source="variant.title", read_only=True, default=None)

    class Meta:
        model = ProductOffer
        fields = [
            "id", "store", "variant", "variant_title", "price_sar", "original_price_sar",
            "coupon_code", "coupon_description", "in_stock", "last_synced_at",
            "price_updated_at", "redirect_url", "is_stale",
        ]

    def get_redirect_url(self, obj):
        return f"/go/{obj.pk}"

    def get_is_stale(self, obj):
        return obj.is_stale()


class ProductOffersResponseSerializer(serializers.Serializer):
    product = serializers.DictField()
    offers = ProductOfferSerializer(many=True)
    currency = serializers.CharField(default="SAR")


class AffiliateAnalyticsResponseSerializer(serializers.Serializer):
    total_clicks = serializers.IntegerField()
    today_clicks = serializers.IntegerField()
    month_clicks = serializers.IntegerField()
    active_offers_without_clicks = serializers.IntegerField()
    by_day = serializers.ListField(child=serializers.DictField())
    by_store = serializers.ListField(child=serializers.DictField())
    by_product = serializers.ListField(child=serializers.DictField())


class AdminAffiliateStoreSerializer(serializers.ModelSerializer):
    offer_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = AffiliateStore
        fields = [
            "id", "name", "slug", "merchant_key", "network", "external_store_id", "logo",
            "website_url", "allowed_domains", "price_freshness_hours", "is_active",
            "offer_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "offer_count"]

    def validate(self, attrs):
        instance = self.instance or AffiliateStore()
        for key, value in attrs.items():
            setattr(instance, key, value)
        try:
            instance.full_clean(exclude=["logo"], validate_unique=False, validate_constraints=False)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        duplicate = AffiliateStore.objects.exclude(pk=instance.pk).filter(slug=instance.slug).exists()
        if duplicate:
            raise serializers.ValidationError({"slug": "هذا المعرف مستخدم بالفعل."})
        if instance.external_store_id and AffiliateStore.objects.exclude(pk=instance.pk).filter(
            network=instance.network, external_store_id=instance.external_store_id,
        ).exists():
            raise serializers.ValidationError({"external_store_id": "هذا المعرف الخارجي مسجل لهذه الشبكة بالفعل."})
        return attrs


class AdminProductOfferSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    store_name = serializers.CharField(source="store.name", read_only=True)

    class Meta:
        model = ProductOffer
        fields = [
            "id", "product", "product_name", "product_slug", "variant", "store", "store_name",
            "affiliate_url", "price_sar", "original_price_sar", "coupon_code", "coupon_description",
            "external_sku", "asin", "external_offer_id", "in_stock", "is_active", "last_synced_at",
            "price_updated_at", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "last_synced_at", "price_updated_at", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance or ProductOffer()
        for key, value in attrs.items():
            setattr(instance, key, value)
        try:
            instance.full_clean(validate_unique=False, validate_constraints=False)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        if instance.is_active and instance.product_id and instance.store_id:
            identity_source = instance.external_offer_id or instance.affiliate_url
            if identity_source:
                source = f"{instance.product_id}:{instance.variant_id or 0}:{instance.store_id}:{identity_source}"
                identity = hashlib.sha256(source.encode("utf-8")).hexdigest()
                duplicate = ProductOffer.objects.filter(
                    product_id=instance.product_id,
                    variant_id=instance.variant_id,
                    store_id=instance.store_id,
                    offer_identity=identity,
                    is_active=True,
                )
                if instance.pk:
                    duplicate = duplicate.exclude(pk=instance.pk)
                if duplicate.exists():
                    raise serializers.ValidationError({"external_offer_id": "هذا العرض النشط مسجل بالفعل."})
        return attrs

    def create(self, validated_data):
        now = timezone.now()
        validated_data.setdefault("last_synced_at", now)
        validated_data.setdefault("price_updated_at", now)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        now = timezone.now()
        validated_data["last_synced_at"] = now
        if "price_sar" in validated_data and validated_data["price_sar"] != instance.price_sar:
            validated_data["price_updated_at"] = now
        return super().update(instance, validated_data)


class FeedSourceSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source="store.name", read_only=True)
    default_category_name = serializers.CharField(source="default_category.name", read_only=True, default=None)
    latest_run = serializers.SerializerMethodField()
    file = serializers.FileField(write_only=True, required=False)

    class Meta:
        model = FeedSource
        fields = [
            "id", "store", "store_name", "name", "format", "file", "source_url",
            "field_mapping", "auto_create_products", "convert_usd_to_sar",
            "default_category", "default_category_name",
            "enabled", "latest_run", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "default_category_name", "created_at", "updated_at", "latest_run"]

    def get_latest_run(self, obj) -> dict | None:
        run = next(iter(obj.runs.all()), None)
        return FeedSyncRunSerializer(run).data if run else None

    def validate_file(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("الحد الأقصى لحجم الملف 5 ميجابايت.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        uploaded = attrs.get("file")
        source_url = (attrs.get("source_url", getattr(self.instance, "source_url", "")) or "").strip()
        if "source_url" in attrs:
            attrs["source_url"] = source_url
        has_existing_file = bool(self.instance and self.instance.file and getattr(self.instance.file, "name", ""))
        format_value = attrs.get("format", getattr(self.instance, "format", ""))

        if not uploaded and not source_url and not has_existing_file:
            raise serializers.ValidationError({"file": "أرفق ملف المصدر أو أدخل رابط التغذية (HTTPS)."})
        if source_url:
            try:
                attrs["source_url"] = validate_remote_feed_url(source_url)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"source_url": exc.messages[0] if hasattr(exc, "messages") else str(exc)}) from exc
        if uploaded:
            expected_map = {
                FeedSource.Format.CSV: ".csv",
                FeedSource.Format.XML: ".xml",
                FeedSource.Format.JSON: ".json",
            }
            expected = expected_map.get(format_value, "")
            if expected and not uploaded.name.lower().endswith(expected):
                raise serializers.ValidationError({"file": f"يجب أن يتطابق امتداد الملف مع الصيغة {format_value.upper()}."})
        return attrs

    def validate_field_mapping(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("خريطة الحقول يجب أن تكون كائناً.")
        if set(value) - NORMALIZED_FIELDS or any(not isinstance(item, str) for item in value.values()):
            raise serializers.ValidationError("خريطة الحقول تحتوي مفاتيح أو قيم غير صالحة.")
        return value


class FeedSyncRunSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)

    class Meta:
        model = FeedSyncRun
        fields = [
            "id", "source", "source_name", "started_at", "finished_at", "status", "records_read",
            "records_valid", "products_created", "products_updated", "offers_created",
            "offers_updated", "offers_deactivated", "records_rejected", "error_summary",
        ]
        read_only_fields = fields


class AdminClickLogSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="offer.product.name", read_only=True)
    store_name = serializers.CharField(source="offer.store.name", read_only=True)

    class Meta:
        model = ClickLog
        fields = ["id", "offer", "product_name", "store_name", "clicked_at"]
        read_only_fields = fields


class AffiliateQuickProductSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    name_en = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.filter(is_active=True))
    brand = serializers.PrimaryKeyRelatedField(
        queryset=Brand.objects.filter(is_active=True), required=False, allow_null=True
    )
    store = serializers.PrimaryKeyRelatedField(queryset=AffiliateStore.objects.filter(is_active=True))
    affiliate_url = serializers.URLField(max_length=1000)
    price_sar = serializers.DecimalField(max_digits=10, decimal_places=2)
    original_price_sar = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, allow_null=True
    )
    coupon_code = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    coupon_description = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    image_url = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    description = serializers.CharField(max_length=4000, required=False, allow_blank=True, default="")
    barcode = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    in_stock = serializers.BooleanField(required=False, default=True)
    is_featured = serializers.BooleanField(required=False, default=False)
    is_best_seller = serializers.BooleanField(required=False, default=False)

    def validate_image_url(self, value):
        cleaned = (value or "").strip()
        if cleaned and not safe_image_url(cleaned):
            raise serializers.ValidationError("يجب أن يكون رابط الصورة HTTPS صالحاً أو مسار أصل محلي (/assets/...).")
        return cleaned

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if attrs["price_sar"] <= 0:
            raise serializers.ValidationError({"price_sar": "يجب أن يكون السعر أكبر من صفر."})
        original = attrs.get("original_price_sar")
        if original is not None and original < 0:
            raise serializers.ValidationError({"original_price_sar": "السعر السابق يجب أن يكون غير سالب."})
        candidate = ProductOffer(
            store=attrs["store"],
            affiliate_url=attrs["affiliate_url"],
            price_sar=attrs["price_sar"],
            original_price_sar=original,
        )
        try:
            candidate.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        return attrs
