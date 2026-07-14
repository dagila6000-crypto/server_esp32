from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from customers.models import Customer

from .models import Contract, Invoice, Payment, validate_escalation_plan


class BillingModelTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.contractor = user_model.objects.create_user(username='contractor2', role=user_model.Role.CONTRACTOR)
        self.staff = user_model.objects.create_user(username='staff2', role=user_model.Role.STAFF)
        self.customer = Customer.objects.create(
            contractor=self.contractor,
            first_name='Grace',
            last_name='Hopper',
            phone_primary='222',
        )
        self.contract = Contract.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            service_level=Contract.ServiceLevel.BASIC,
            start_date=timezone.localdate(),
            monthly_fee='50.00',
            escalation_plan=[{'step': 1, 'action': 'CALL_CUSTOMER', 'timeout_seconds': 60}],
        )

    def test_escalation_plan_validator_rejects_invalid_action(self):
        with self.assertRaises(ValidationError):
            validate_escalation_plan([{'step': 1, 'action': 'INVALID', 'timeout_seconds': 60}])

    def test_payment_requires_staff_recorder(self):
        invoice = Invoice.objects.create(
            contract=self.contract,
            period_start=timezone.localdate(),
            period_end=timezone.localdate(),
            amount='50.00',
            due_date=timezone.localdate(),
        )
        payment = Payment(invoice=invoice, amount='50.00', method='cash', recorded_by=self.contractor)

        with self.assertRaises(ValidationError):
            payment.full_clean()
