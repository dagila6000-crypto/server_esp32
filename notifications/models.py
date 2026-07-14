from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Channel(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        EMAIL = 'EMAIL', 'Email'
        SMS = 'SMS', 'SMS'
        SYSTEM = 'SYSTEM', 'System'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True,
        blank=True,
    )
    channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.ADMIN)
    subject = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    related_alert = models.ForeignKey('operations.Alert', on_delete=models.SET_NULL, null=True, blank=True)
    related_contract = models.ForeignKey('billing.Contract', on_delete=models.SET_NULL, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.subject
