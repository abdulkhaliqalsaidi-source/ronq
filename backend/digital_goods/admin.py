from django.contrib import admin
from .models import DigitalCode, DigitalDownloadFile, DigitalProductMetadata


@admin.register(DigitalProductMetadata)
class DigitalProductMetadataAdmin(admin.ModelAdmin):
    list_display = ("product", "platform", "region")
    search_fields = ("product__name", "platform", "region")


@admin.register(DigitalCode)
class DigitalCodeAdmin(admin.ModelAdmin):
    list_display = ("product", "batch_number", "is_assigned", "assigned_at", "revealed_at", "created_at")
    list_filter = ("is_assigned", "product")
    search_fields = ("product__name", "batch_number")
    readonly_fields = ("encrypted_code", "assigned_order_item", "assigned_at", "revealed_at", "created_at")


@admin.register(DigitalDownloadFile)
class DigitalDownloadFileAdmin(admin.ModelAdmin):
    list_display = ("product", "title", "file_format", "download_limit", "created_at")
    search_fields = ("product__name", "title")
