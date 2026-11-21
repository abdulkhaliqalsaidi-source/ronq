from django.db.models import Q
from rest_framework import serializers
from .models import (
    AttributeDefinition,
    BookMetadata,
    Brand,
    BundleItem,
    Category,
    Collection,
    Product,
    ProductAttributeValue,
    ProductBundle,
    ProductImage,
    ProductVariant,
    WarrantyPlan,
)


def resolve_asset_or_media_url(file_field, request=None) -> str | None:
    """Helper to return absolute or relative web paths for images cleanly."""
    if not file_field:
        return None
    val = str(file_field)
    if val.startswith("/") or val.startswith("http://") or val.startswith("https://"):
        return val
    try:
        url = file_field.url
        return request.build_absolute_uri(url) if request else url
    except Exception:
        return f"/{val}" if not val.startswith("/") else val


class BrandSerializer(serializers.ModelSerializer):
    logo = serializers.SerializerMethodField()
    banner = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = ["id", "name", "name_en", "slug", "logo", "banner", "is_featured"]

    def get_logo(self, obj):
        return resolve_asset_or_media_url(obj.logo, self.context.get("request"))

    def get_banner(self, obj):
        return resolve_asset_or_media_url(obj.banner, self.context.get("request"))


class CategorySerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    icon = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "name_en", "slug", "parent", "image", "icon", "icon_name", "is_featured", "sort_order"]

    def get_image(self, obj):
        return resolve_asset_or_media_url(obj.image, self.context.get("request"))

    def get_icon(self, obj):
        return resolve_asset_or_media_url(obj.icon, self.context.get("request"))


class CategoryTreeSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    icon = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "name_en", "slug", "image", "icon", "icon_name", "is_featured", "sort_order", "children"]

    def get_image(self, obj):
        return resolve_asset_or_media_url(obj.image, self.context.get("request"))

    def get_icon(self, obj):
        return resolve_asset_or_media_url(obj.icon, self.context.get("request"))

    def get_children(self, obj):
        # Prefetched in queryset
        active_children = [c for c in obj.children.all() if c.is_active]
        return CategoryTreeSerializer(active_children, many=True, context=self.context).data


class CollectionSerializer(serializers.ModelSerializer):
    products_count = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = ["id", "name", "name_en", "slug", "banner", "products_count"]

    def get_products_count(self, obj):
        return obj.products.filter(is_active=True).count()


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "sort_order"]


class ProductVariantSerializer(serializers.ModelSerializer):
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProductVariant
        fields = [
            "id", "title", "sku", "barcode", "price", "compare_at_price",
            "effective_price", "stock_quantity", "condition", "attributes", "is_in_stock",
        ]


class BookMetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookMetadata
        fields = [
            "isbn", "author", "publisher", "translator", "pages_count",
            "publish_year", "cover_type", "language", "sample_pdf",
        ]


class ProductAttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source="attribute.name", read_only=True)
    attribute_code = serializers.CharField(source="attribute.code", read_only=True)

    class Meta:
        model = ProductAttributeValue
        fields = ["attribute_code", "attribute_name", "value"]


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views — only first image and summary flags."""

    primary_image = serializers.SerializerMethodField()
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    brand_name = serializers.CharField(source="brand.name", read_only=True)
    brand_slug = serializers.CharField(source="brand.slug", read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "name_en", "slug", "sku", "barcode", "item_type",
            "category", "category_name", "category_slug",
            "brand", "brand_name", "brand_slug",
            "price", "compare_at_price", "discount_percentage",
            "stock_quantity", "is_in_stock", "primary_image",
            "is_featured", "is_best_seller", "rating_cache", "reviews_count_cache",
        ]

    def get_primary_image(self, obj):
        first = obj.images.first()
        if first and first.image:
            request = self.context.get("request")
            return request.build_absolute_uri(first.image.url) if request else first.image.url
        return obj.attributes.get("_primary_image") or None


class WarrantyPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = WarrantyPlan
        fields = ["id", "name", "duration_months", "price", "coverage_details"]


class BundleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    product_price = serializers.DecimalField(source="product.price", max_digits=12, decimal_places=2, read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = BundleItem
        fields = ["id", "product", "product_name", "product_slug", "product_price", "primary_image", "quantity"]

    def get_primary_image(self, obj):
        first = obj.product.images.first()
        if first and first.image:
            request = self.context.get("request")
            return request.build_absolute_uri(first.image.url) if request else first.image.url
        return obj.product.attributes.get("_primary_image") or None


class ProductBundleSerializer(serializers.ModelSerializer):
    items = BundleItemSerializer(many=True, read_only=True)
    savings_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = ProductBundle
        fields = [
            "id", "name", "slug", "description", "bundle_price",
            "original_price", "savings_amount", "image", "items", "created_at",
        ]


class ProductDetailSerializer(serializers.ModelSerializer):
    """Full serializer for single product view — images, variants, books, attributes, warranties."""

    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    book_details = BookMetadataSerializer(read_only=True)
    attribute_values = ProductAttributeValueSerializer(many=True, read_only=True)
    warranty_plans = serializers.SerializerMethodField()
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    primary_image = serializers.SerializerMethodField()
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    attributes = serializers.SerializerMethodField()

    def get_primary_image(self, obj):
        first = obj.images.first()
        if first and first.image:
            request = self.context.get("request")
            return request.build_absolute_uri(first.image.url) if request else first.image.url
        return obj.attributes.get("_primary_image") or None

    def get_attributes(self, obj):
        return {
            key: value
            for key, value in (obj.attributes or {}).items()
            if not key.startswith("_")
        }

    def get_warranty_plans(self, obj):
        plans = WarrantyPlan.objects.filter(
            Q(product=obj) | Q(category=obj.category, product__isnull=True),
            is_active=True,
        ).distinct()
        return WarrantyPlanSerializer(plans, many=True).data

    class Meta:
        model = Product
        fields = [
            "id", "name", "name_en", "slug", "sku", "barcode", "item_type",
            "description", "warranty_info", "category", "category_slug", "brand",
            "primary_image", "price", "compare_at_price", "discount_percentage",
            "stock_quantity", "is_in_stock", "is_featured", "is_best_seller",
            "rating_cache", "reviews_count_cache",
            "attributes", "images", "variants", "book_details", "attribute_values",
            "warranty_plans", "created_at",
        ]
