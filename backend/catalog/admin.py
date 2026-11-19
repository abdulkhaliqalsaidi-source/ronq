from django.contrib import admin
from .models import (
    Brand,
    Category,
    Collection,
    Product,
    ProductVariant,
    ProductImage,
    BookMetadata,
    AttributeDefinition,
    ProductAttributeValue,
    ProductBundle,
    BundleItem,
    WarrantyPlan,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "sort_order")


class ProductVariantInline(admin.StackedInline):
    model = ProductVariant
    extra = 0
    fields = ("title", "sku", "barcode", "price", "compare_at_price", "stock_quantity", "condition", "is_active", "attributes")


class BookMetadataInline(admin.StackedInline):
    model = BookMetadata
    can_delete = True
    verbose_name = "بيانات الكتاب المطبوع"
    verbose_name_plural = "بيانات الكتاب المطبوع"
    fields = ("isbn", "author", "publisher", "translator", "language", "pages_count", "publish_year", "cover_type", "sample_pdf")


class ProductAttributeValueInline(admin.TabularInline):
    model = ProductAttributeValue
    extra = 1
    fields = ("attribute", "value")


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "name_en", "slug", "is_featured", "is_active", "sort_order")
    list_editable = ("is_featured", "is_active", "sort_order")
    search_fields = ("name", "name_en", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "name_en", "parent", "is_featured", "is_active", "sort_order")
    list_editable = ("is_featured", "is_active", "sort_order")
    list_filter = ("is_active", "is_featured", "parent")
    search_fields = ("name", "name_en", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("name", "name_en", "slug", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    search_fields = ("name", "name_en", "slug")
    filter_horizontal = ("products",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "brand", "item_type", "price", "stock_quantity", "is_featured", "is_best_seller", "is_active")
    list_editable = ("price", "stock_quantity", "is_featured", "is_best_seller", "is_active")
    list_filter = ("is_active", "is_featured", "is_best_seller", "item_type", "category", "brand")
    search_fields = ("name", "name_en", "sku", "barcode", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "rating_cache", "reviews_count_cache")
    inlines = [ProductImageInline, ProductVariantInline, BookMetadataInline, ProductAttributeValueInline]
    fieldsets = (
        ("المعلومات الأساسية", {"fields": ("name", "name_en", "slug", "category", "brand", "item_type", "tax_class", "description")}),
        ("التعريف والباركود", {"fields": ("sku", "barcode", "warranty_info")}),
        ("السعر والمخزون", {"fields": ("price", "compare_at_price", "stock_quantity")}),
        ("حالة العرض والترويج", {"fields": ("is_active", "is_featured", "is_best_seller", "attributes")}),
        ("التقييمات والتواريخ", {"fields": ("rating_cache", "reviews_count_cache", "created_at")}),
    )


@admin.register(AttributeDefinition)
class AttributeDefinitionAdmin(admin.ModelAdmin):
    list_display = ("name", "name_en", "code", "is_filterable", "sort_order")
    list_editable = ("is_filterable", "sort_order")
    search_fields = ("name", "name_en", "code")


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("product", "title", "sku", "price", "stock_quantity", "condition", "is_active")
    list_filter = ("condition", "is_active")
    search_fields = ("title", "sku", "barcode", "product__name")


class BundleItemInline(admin.TabularInline):
    model = BundleItem
    extra = 1
    autocomplete_fields = ["product"]


@admin.register(ProductBundle)
class ProductBundleAdmin(admin.ModelAdmin):
    list_display = ("name", "bundle_price", "original_price", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [BundleItemInline]


@admin.register(WarrantyPlan)
class WarrantyPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "duration_months", "price", "product", "category", "is_active")
    list_filter = ("duration_months", "is_active")
    search_fields = ("name", "coverage_details")

