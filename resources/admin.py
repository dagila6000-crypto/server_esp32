from django.contrib import admin

from .models import NearAmbulance, NearHospital


@admin.register(NearAmbulance)
class NearAmbulanceAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_phone', 'service_radius_km', 'available_24h', 'is_active')
    list_filter = ('available_24h', 'is_active')
    search_fields = ('name', 'contact_phone')


@admin.register(NearHospital)
class NearHospitalAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_phone', 'has_emergency_department', 'has_trauma_unit', 'has_cardiac_unit', 'is_active')
    list_filter = ('has_emergency_department', 'has_trauma_unit', 'has_cardiac_unit', 'is_active')
    search_fields = ('name', 'contact_phone')
