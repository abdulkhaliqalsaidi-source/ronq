from django.contrib import admin
from .models import Customer, PhoneLoginChallenge


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "created_at")
    search_fields = ("name", "phone")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)


@admin.register(PhoneLoginChallenge)
class PhoneLoginChallengeAdmin(admin.ModelAdmin):
    list_display = ("phone", "created_at", "expires_at", "used_at", "attempts")
    search_fields = ("phone",)
    readonly_fields = ("phone", "code_hash", "created_at", "expires_at", "used_at", "attempts")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
