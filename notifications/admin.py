from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('subject', 'recipient', 'channel', 'is_read', 'created_at')
    list_filter = ('channel', 'is_read', 'created_at')
    search_fields = ('subject', 'body', 'recipient__username')
    readonly_fields = ('created_at',)
