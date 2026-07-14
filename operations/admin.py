from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import Alert, AlertHistory, OperatorPool


class AlertHistoryInline(admin.TabularInline):
    model = AlertHistory
    extra = 0
    can_delete = False
    readonly_fields = ('actor', 'previous_status', 'new_status', 'changed_fields', 'notes', 'created_at')

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(OperatorPool)
class OperatorPoolAdmin(admin.ModelAdmin):
    list_display = ('name', 'manager', 'timezone', 'max_concurrent_alerts', 'is_active')
    list_filter = ('is_active', 'timezone')
    search_fields = ('name', 'manager__username')
    filter_horizontal = ('operators',)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        invalid = form.instance.operators.exclude(role='OPERATOR')
        if invalid.exists():
            raise ValidationError('Pool operators must have OPERATOR role.')


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('id', 'alert_type', 'customer', 'status', 'severity', 'assigned_pool', 'assigned_operator', 'received_at')
    list_filter = ('alert_type', 'status', 'severity', 'assigned_pool')
    search_fields = ('customer__first_name', 'customer__last_name', 'probe__device_id', 'assigned_operator__username')
    readonly_fields = ('received_at', 'updated_at', 'closed_at')
    date_hierarchy = 'received_at'
    inlines = (AlertHistoryInline,)


@admin.register(AlertHistory)
class AlertHistoryAdmin(admin.ModelAdmin):
    list_display = ('alert', 'actor', 'previous_status', 'new_status', 'created_at')
    list_filter = ('new_status', 'created_at')
    search_fields = ('alert__customer__first_name', 'alert__customer__last_name', 'actor__username', 'notes')
    readonly_fields = ('alert', 'actor', 'previous_status', 'new_status', 'changed_fields', 'notes', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
