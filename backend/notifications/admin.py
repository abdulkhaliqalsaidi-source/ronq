from django.contrib import admin
from .models import NotificationTemplate, NotificationLog


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "channel", "is_active", "updated_at")
    list_filter = ("channel", "is_active")
    search_fields = ("code", "name", "subject_template", "body_template")


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("recipient", "channel", "template", "status", "created_at", "sent_at")
    list_filter = ("channel", "status", "created_at")
    search_fields = ("recipient", "subject", "content", "error_message")
    readonly_fields = ("created_at", "sent_at")
