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
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "sort_order")


class ProductVariantInline(admin.StackedInline):
    model = ProductVariant
    extra = 0
    fields = ("title", "sku", "barcode", "condition", "is_active", "attributes")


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
    list_display = ("name", "category", "brand", "item_type", "is_featured", "is_best_seller", "is_active")
    list_editable = ("is_featured", "is_best_seller", "is_active")
    list_filter = ("is_active", "is_featured", "is_best_seller", "item_type", "category", "brand")
    search_fields = ("name", "name_en", "sku", "barcode", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "rating_cache", "reviews_count_cache")
    inlines = [ProductImageInline, ProductVariantInline, BookMetadataInline, ProductAttributeValueInline]
    fieldsets = (
        ("المعلومات الأساسية", {"fields": ("name", "name_en", "slug", "category", "brand", "item_type", "tax_class", "description")}),
        ("التعريف والباركود", {"fields": ("sku", "barcode")}),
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
    list_display = ("product", "title", "sku", "condition", "is_active")
    list_filter = ("condition", "is_active")
    search_fields = ("title", "sku", "barcode", "product__name")
