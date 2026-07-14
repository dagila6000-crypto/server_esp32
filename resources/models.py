from django.db import models


class NearAmbulance(models.Model):
    name = models.CharField(max_length=200)
    contact_phone = models.CharField(max_length=40, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    service_radius_km = models.DecimalField(max_digits=5, decimal_places=2, default=10)
    available_24h = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class NearHospital(models.Model):
    name = models.CharField(max_length=200)
    contact_phone = models.CharField(max_length=40, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    has_emergency_department = models.BooleanField(default=True)
    has_trauma_unit = models.BooleanField(default=False)
    has_cardiac_unit = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name
