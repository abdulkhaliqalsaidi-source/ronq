from django.contrib import admin
from .models import (
    NewsletterSubscriber,
    StoreSettings,
    TaxClass,
    HeroBanner,
    PromoBanner,
    StaticPage,
    FAQItem,
)


@admin.register(StoreSettings)
class StoreSettingsAdmin(admin.ModelAdmin):
    """Singleton admin — hides the 'Add' button since only one record exists."""

    fieldsets = (
        ("الهوية", {"fields": ("store_name", "logo", "primary_color", "secondary_color")}),
        ("التواصل", {"fields": ("whatsapp_number",)}),
        ("الماليات", {"fields": ("currency", "usd_rate")}),
        ("السياسات", {"fields": ("return_policy",)}),
        ("الوحدات", {"fields": ("enable_delivery", "enable_wallet_payment")}),
    )

    def has_add_permission(self, request):
        return not StoreSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("email",)
    readonly_fields = ("created_at",)


@admin.register(TaxClass)
class TaxClassAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "rate", "is_default")
    list_editable = ("rate", "is_default")
    search_fields = ("name", "code")


@admin.register(HeroBanner)
class HeroBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "badge_text", "sort_order", "is_active", "starts_at", "ends_at")
    list_editable = ("sort_order", "is_active")
    search_fields = ("title", "subtitle", "link_url")


@admin.register(PromoBanner)
class PromoBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "position", "sort_order", "is_active")
    list_editable = ("position", "sort_order", "is_active")
    list_filter = ("position", "is_active")
    search_fields = ("title", "link_url")


@admin.register(StaticPage)
class StaticPageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "is_published", "created_at")
    list_filter = ("is_published",)
    search_fields = ("title", "title_en", "slug", "content")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(FAQItem)
class FAQItemAdmin(admin.ModelAdmin):
    list_display = ("question", "category", "sort_order", "is_active")
    list_editable = ("category", "sort_order", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("question", "question_en", "answer")

