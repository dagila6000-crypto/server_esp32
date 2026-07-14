import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Customer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='beneficiary_profile',
    )
    contractor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='contracted_beneficiaries',
    )
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone_primary = models.CharField(max_length=40)
    phone_secondary = models.CharField(max_length=40, blank=True)
    language_preference = models.CharField(max_length=30, default='en')
    address = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    emergency_medical_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.user and self.user.role != self.user.Role.BENEFICIARY:
            raise ValidationError({'user': 'Linked login user must have BENEFICIARY role.'})
        if self.contractor and self.contractor.role != self.contractor.Role.CONTRACTOR:
            raise ValidationError({'contractor': 'Contractor must have CONTRACTOR role.'})

    def __str__(self):
        return f'{self.first_name} {self.last_name}'


class CustomerRelative(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='relatives')
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=40)
    relationship = models.CharField(max_length=100, blank=True)
    priority = models.PositiveIntegerField(default=1)
    can_access_property = models.BooleanField(default=False)

    class Meta:
        ordering = ['priority', 'name']
        unique_together = [('customer', 'priority')]

    def __str__(self):
        return f'{self.name} ({self.customer})'


class CustomerNeighbor(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='neighbors')
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=40)
    address_notes = models.TextField(blank=True)
    priority = models.PositiveIntegerField(default=1)
    has_key = models.BooleanField(default=False)

    class Meta:
        ordering = ['priority', 'name']
        unique_together = [('customer', 'priority')]

    def __str__(self):
        return f'{self.name} ({self.customer})'


class MonitoringSchedule(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='monitoring_schedules')
    check_time = models.TimeField()
    days_of_week = models.CharField(max_length=30, help_text='Comma-separated weekday numbers, Monday=1.')
    next_scheduled_check = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.customer} at {self.check_time}'


class ProbeDevice(models.Model):
    class DeviceType(models.TextChoices):
        SOS_BUTTON = 'SOS_BUTTON', 'SOS button'
        AUDIO_MONITOR = 'AUDIO_MONITOR', 'Audio monitor'
        FALL_SENSOR = 'FALL_SENSOR', 'Fall sensor'
        VITAL_SIGN_MONITOR = 'VITAL_SIGN_MONITOR', 'Vital sign monitor'

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='probe_devices',
    )
    device_id = models.CharField(max_length=80, unique=True)
    device_type = models.CharField(max_length=30, choices=DeviceType.choices)
    firmware = models.CharField(max_length=80, blank=True)
    battery_level = models.PositiveSmallIntegerField(null=True, blank=True)
    signal_strength = models.IntegerField(null=True, blank=True)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    is_online = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    auth_token = models.CharField(max_length=64, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['device_id']),
            models.Index(fields=['is_online']),
        ]

    def save(self, *args, **kwargs):
        if not self.auth_token:
            self.auth_token = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def mark_heartbeat(self, **fields):
        for field, value in fields.items():
            if value is not None and hasattr(self, field):
                setattr(self, field, value)
        self.last_heartbeat = timezone.now()
        self.is_online = True
        self.save()

    def __str__(self):
        return self.device_id
