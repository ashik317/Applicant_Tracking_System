from django.contrib import admin

from notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "recipient", "notification_type", "read_at", "created_at"]
    list_filter = ["notification_type"]
    search_fields = ["title", "recipient__email"]
    autocomplete_fields = ["recipient", "application", "created_by", "updated_by"]
