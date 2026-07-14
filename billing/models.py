from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


VALID_ESCALATION_ACTIONS = {
    'CALL_CUSTOMER',
    'CALL_RELATIVE',
    'CALL_NEIGHBOR',
    'DISPATCH_AMBULANCE',
    'DISPATCH_HOSPITAL',
    'NOTIFY_MANAGER',
}


def validate_escalation_plan(value):
    if not isinstance(value, list):
        raise ValidationError('Escalation plan must be a list of steps.')
    expected_step = 1
    for item in value:
        if not isinstance(item, dict):
            raise ValidationError('Each escalation step must be an object.')
        missing = {'step', 'action', 'timeout_seconds'} - set(item)
        if missing:
            raise ValidationError(f'Escalation step is missing: {", ".join(sorted(missing))}.')
        if item['step'] != expected_step:
            raise ValidationError('Escalation steps must be ordered starting at 1.')
        if item['action'] not in VALID_ESCALATION_ACTIONS:
            raise ValidationError(f'Invalid escalation action: {item["action"]}.')
        if not isinstance(item['timeout_seconds'], int) or item['timeout_seconds'] <= 0:
            raise ValidationError('Step timeout_seconds must be a positive integer.')
        expected_step += 1


class Contract(models.Model):
    class ServiceLevel(models.TextChoices):
        MONITORING_24H = 'MONITORING_24H', '24-hour monitoring'
        BASIC = 'BASIC', 'Basic'
        PREMIUM = 'PREMIUM', 'Premium'
        CUSTOM = 'CUSTOM', 'Custom'

    class PaymentStatus(models.TextChoices):
        CURRENT = 'CURRENT', 'Current'
        OVERDUE = 'OVERDUE', 'Overdue'
        SUSPENDED = 'SUSPENDED', 'Suspended'

    contractor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='contracts')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='contracts')
    service_level = models.CharField(max_length=30, choices=ServiceLevel.choices)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    monthly_fee = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.CURRENT)
    is_active = models.BooleanField(default=True)
    preferred_pool = models.ForeignKey(
        'operations.OperatorPool',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='preferred_contracts',
    )
    escalation_plan = models.JSONField(default=list, validators=[validate_escalation_plan])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['is_active', 'payment_status']),
        ]

    def clean(self):
        if self.contractor and self.contractor.role != self.contractor.Role.CONTRACTOR:
            raise ValidationError({'contractor': 'Contractor must have CONTRACTOR role.'})
        if self.monthly_fee is not None and self.monthly_fee < 0:
            raise ValidationError({'monthly_fee': 'Monthly fee cannot be negative.'})

    @property
    def can_receive_alerts(self):
        return self.is_active and self.payment_status != self.PaymentStatus.SUSPENDED

    def __str__(self):
        return f'{self.customer} - {self.service_level}'


class Invoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SENT = 'SENT', 'Sent'
        PAID = 'PAID', 'Paid'
        OVERDUE = 'OVERDUE', 'Overdue'
        CANCELLED = 'CANCELLED', 'Cancelled'

    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name='invoices')
    period_start = models.DateField()
    period_end = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['due_date', 'status']),
        ]

    def clean(self):
        if self.amount is not None and self.amount < 0:
            raise ValidationError({'amount': 'Invoice amount cannot be negative.'})

    def __str__(self):
        return f'Invoice {self.id or "new"} - {self.contract}'


class Payment(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=80)
    reference = models.CharField(max_length=120, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='recorded_payments')
    recorded_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.amount is not None and self.amount < 0:
            raise ValidationError({'amount': 'Payment amount cannot be negative.'})
        if self.recorded_by and self.recorded_by.role != self.recorded_by.Role.STAFF:
            raise ValidationError({'recorded_by': 'Payments must be recorded by STAFF users.'})

    def __str__(self):
        return f'{self.amount} for invoice {self.invoice_id}'


class ContractModificationRequest(models.Model):
    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        PROCESSED = 'PROCESSED', 'Processed'

    contract = models.ForeignKey(Contract, on_delete=models.PROTECT, related_name='modification_requests')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='contract_requests')
    request_text = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    staff_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.requested_by and self.requested_by.role != self.requested_by.Role.CONTRACTOR:
            raise ValidationError({'requested_by': 'Only CONTRACTOR users can request contract modifications.'})

    def __str__(self):
        return f'{self.contract} request'
