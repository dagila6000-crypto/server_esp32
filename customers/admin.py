from django.contrib import admin

from .models import Customer, CustomerNeighbor, CustomerRelative, MonitoringSchedule, ProbeDevice


class CustomerRelativeInline(admin.TabularInline):
    model = CustomerRelative
    extra = 0


class CustomerNeighborInline(admin.TabularInline):
    model = CustomerNeighbor
    extra = 0


class ProbeDeviceInline(admin.TabularInline):
    model = ProbeDevice
    extra = 0
    readonly_fields = ('auth_token',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'contractor', 'phone_primary', 'language_preference')
    list_filter = ('language_preference',)
    search_fields = ('first_name', 'last_name', 'phone_primary', 'phone_secondary', 'contractor__username')
    inlines = (CustomerRelativeInline, CustomerNeighborInline, ProbeDeviceInline)


@admin.register(CustomerRelative)
class CustomerRelativeAdmin(admin.ModelAdmin):
    list_display = ('name', 'customer', 'phone', 'priority', 'can_access_property')
    list_filter = ('can_access_property',)
    search_fields = ('name', 'phone', 'customer__first_name', 'customer__last_name')


@admin.register(CustomerNeighbor)
class CustomerNeighborAdmin(admin.ModelAdmin):
    list_display = ('name', 'customer', 'phone', 'priority', 'has_key')
    list_filter = ('has_key',)
    search_fields = ('name', 'phone', 'customer__first_name', 'customer__last_name')


@admin.register(MonitoringSchedule)
class MonitoringScheduleAdmin(admin.ModelAdmin):
    list_display = ('customer', 'check_time', 'days_of_week', 'next_scheduled_check', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('customer__first_name', 'customer__last_name')


@admin.register(ProbeDevice)
class ProbeDeviceAdmin(admin.ModelAdmin):
    list_display = ('device_id', 'device_type', 'customer', 'is_active', 'is_online', 'last_heartbeat')
    list_filter = ('device_type', 'is_active', 'is_online')
    search_fields = ('device_id', 'customer__first_name', 'customer__last_name')
    readonly_fields = ('auth_token', 'created_at', 'updated_at')
