from django.contrib import admin

from .models import AffiliateStore, ClickLog, FeedSource, FeedSyncRun, ProductOffer


@admin.register(AffiliateStore)
class AffiliateStoreAdmin(admin.ModelAdmin):
    list_display = ("name", "network", "merchant_key", "is_active", "updated_at")
    list_filter = ("network", "is_active")
    search_fields = ("name", "merchant_key", "external_store_id")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ProductOffer)
class ProductOfferAdmin(admin.ModelAdmin):
    list_display = ("product", "store", "price_sar", "in_stock", "is_active", "last_synced_at")
    list_filter = ("is_active", "in_stock", "store__network")
    search_fields = ("product__name", "product__slug", "store__name", "external_sku", "asin")
    readonly_fields = ("offer_identity", "created_at", "updated_at")


@admin.register(ClickLog)
class ClickLogAdmin(admin.ModelAdmin):
    list_display = ("offer", "clicked_at")
    list_filter = ("clicked_at",)
    readonly_fields = ("offer", "clicked_at", "referrer", "user_agent", "ip_hash")
    search_fields = ("offer__product__name", "offer__store__name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FeedSource)
class FeedSourceAdmin(admin.ModelAdmin):
    list_display = ("name", "store", "format", "enabled", "updated_at")
    list_filter = ("format", "enabled", "store")
    search_fields = ("name", "store__name")
    readonly_fields = ("created_at", "updated_at")
    exclude = ("file",)


@admin.register(FeedSyncRun)
class FeedSyncRunAdmin(admin.ModelAdmin):
    list_display = ("source", "status", "records_read", "records_rejected", "started_at", "finished_at")
    list_filter = ("status", "started_at")
    readonly_fields = tuple(field.name for field in FeedSyncRun._meta.fields)
    ordering = ("-started_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
