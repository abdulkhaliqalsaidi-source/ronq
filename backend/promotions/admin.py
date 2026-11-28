from django.contrib import admin
from .models import BankBinPromotion, Coupon, FreeGiftRule, GiftCard


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_type", "discount_value", "min_order_amount", "usage_count", "usage_limit", "is_active", "valid_until")
    list_filter = ("discount_type", "is_active")
    search_fields = ("code", "description")
    readonly_fields = tuple(field.name for field in Coupon._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")


@admin.register(GiftCard)
class GiftCardAdmin(admin.ModelAdmin):
    list_display = ("code", "initial_balance", "current_balance", "is_active", "expires_at")
    list_filter = ("is_active",)
    search_fields = ("code",)
    readonly_fields = tuple(field.name for field in GiftCard._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")


@admin.register(FreeGiftRule)
class FreeGiftRuleAdmin(admin.ModelAdmin):
    list_display = ("name", "trigger_product", "gift_product", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "trigger_product__name", "gift_product__name")
    readonly_fields = tuple(field.name for field in FreeGiftRule._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")


@admin.register(BankBinPromotion)
class BankBinPromotionAdmin(admin.ModelAdmin):
    list_display = ("name", "bank_name", "discount_percentage", "max_discount", "min_spend", "is_active")
    list_filter = ("is_active", "bank_name")
    search_fields = ("name", "bank_name")
    readonly_fields = tuple(field.name for field in BankBinPromotion._meta.fields)
    actions = None

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_view_permission(self, request, obj=None): return request.user.has_perm(f"{self.model._meta.app_label}.view_{self.model._meta.model_name}")
