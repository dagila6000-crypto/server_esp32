from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


OPEN_ALERT_STATUSES = [
    'ALERT_RECEIVED',
    'CALLING_BACK',
    'ASSISTANCE_NEEDED',
    'NO_REPLY',
    'ESCALATING',
    'INTERVENTION_ACTIVE',
    'FOLLOW_UP',
    'MANAGER_INTERVENTION',
]


class OperatorPool(models.Model):
    name = models.CharField(max_length=200, unique=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='managed_pools',
    )
    operators = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='operator_pools',
    )
    timezone = models.CharField(max_length=80, default='UTC')
    max_concurrent_alerts = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)

    def clean(self):
        if self.manager and self.manager.role != self.manager.Role.MANAGER:
            raise ValidationError({'manager': 'Pool manager must have MANAGER role.'})

    def __str__(self):
        return self.name


class Alert(models.Model):
    class Status(models.TextChoices):
        ALERT_RECEIVED = 'ALERT_RECEIVED', 'Alert received'
        CALLING_BACK = 'CALLING_BACK', 'Calling back'
        FALSE_ALERT = 'FALSE_ALERT', 'False alert'
        NO_ASSISTANCE = 'NO_ASSISTANCE', 'No assistance'
        ASSISTANCE_NEEDED = 'ASSISTANCE_NEEDED', 'Assistance needed'
        NO_REPLY = 'NO_REPLY', 'No reply'
        ESCALATING = 'ESCALATING', 'Escalating'
        INTERVENTION_ACTIVE = 'INTERVENTION_ACTIVE', 'Intervention active'
        FOLLOW_UP = 'FOLLOW_UP', 'Follow up'
        RESOLVED = 'RESOLVED', 'Resolved'
        CLOSED = 'CLOSED', 'Closed'
        MANAGER_INTERVENTION = 'MANAGER_INTERVENTION', 'Manager intervention'

    class Severity(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        VITAL = 'VITAL', 'Vital'

    class AlertType(models.TextChoices):
        EMERGENCY = 'EMERGENCY', 'Emergency'
        PROBE_OFFLINE = 'PROBE_OFFLINE', 'Probe offline'

    probe = models.ForeignKey('customers.ProbeDevice', on_delete=models.PROTECT, related_name='alerts')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='alerts')
    contract = models.ForeignKey('billing.Contract', on_delete=models.SET_NULL, null=True, blank=True, related_name='alerts')
    alert_type = models.CharField(max_length=30, choices=AlertType.choices, default=AlertType.EMERGENCY)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.ALERT_RECEIVED)
    callback_result = models.CharField(max_length=40, blank=True)
    severity = models.CharField(max_length=20, choices=Severity.choices, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    assigned_pool = models.ForeignKey(OperatorPool, on_delete=models.SET_NULL, null=True, blank=True, related_name='alerts')
    assigned_operator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_alerts',
    )
    escalation_step = models.PositiveIntegerField(default=0)
    escalation_plan_snapshot = models.JSONField(default=list, blank=True)
    callback_notes = models.TextField(blank=True)
    intervention_notes = models.TextField(blank=True)
    resolution_notes = models.TextField(blank=True)
    manager_notes = models.TextField(blank=True)
    received_at = models.DateTimeField(default=timezone.now)
    assigned_at = models.DateTimeField(null=True, blank=True)
    callback_started_at = models.DateTimeField(null=True, blank=True)
    escalating_started_at = models.DateTimeField(null=True, blank=True)
    intervention_started_at = models.DateTimeField(null=True, blank=True)
    follow_up_started_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['assigned_pool', 'status']),
            models.Index(fields=['assigned_operator', 'status']),
        ]

    def clean(self):
        if self.assigned_operator and self.assigned_operator.role != self.assigned_operator.Role.OPERATOR:
            raise ValidationError({'assigned_operator': 'Assigned user must have OPERATOR role.'})

    @property
    def is_closed(self):
        return self.status == self.Status.CLOSED

    def __str__(self):
        return f'{self.alert_type} for {self.customer} at {self.received_at:%Y-%m-%d %H:%M}'


class AlertHistory(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    previous_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30)
    changed_fields = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError('AlertHistory records are immutable.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('AlertHistory records are immutable.')

    def __str__(self):
        return f'{self.alert_id}: {self.previous_status} -> {self.new_status}'
