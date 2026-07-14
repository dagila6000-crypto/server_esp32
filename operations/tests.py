import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, TestCase
from django.utils import timezone

from billing.models import Contract
from customers.models import Customer, ProbeDevice

from .models import Alert, AlertHistory, OperatorPool
from .services import (
    auto_close_resolved_alerts,
    close_from_callback,
    create_alert_from_probe,
    execute_next_escalation_step,
    mark_assistance_needed,
    start_callback,
    take_over_alert,
)


class EmergencyWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.manager = user_model.objects.create_user(username='manager', role=user_model.Role.MANAGER)
        self.operator = user_model.objects.create_user(username='operator', role=user_model.Role.OPERATOR)
        self.contractor = user_model.objects.create_user(username='contractor', role=user_model.Role.CONTRACTOR)
        self.staff = user_model.objects.create_user(username='staff', role=user_model.Role.STAFF)
        self.customer = Customer.objects.create(
            contractor=self.contractor,
            first_name='Ada',
            last_name='Lovelace',
            phone_primary='111',
            latitude=13.756331,
            longitude=100.501762,
        )
        self.pool = OperatorPool.objects.create(
            name='Bangkok',
            manager=self.manager,
            timezone='Asia/Bangkok',
            max_concurrent_alerts=5,
        )
        self.pool.operators.add(self.operator)
        self.contract = Contract.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            service_level=Contract.ServiceLevel.MONITORING_24H,
            start_date=timezone.localdate(),
            monthly_fee='100.00',
            preferred_pool=self.pool,
            escalation_plan=[
                {'step': 1, 'action': 'CALL_CUSTOMER', 'timeout_seconds': 60},
                {'step': 2, 'action': 'NOTIFY_MANAGER', 'timeout_seconds': 60},
            ],
        )
        self.probe = ProbeDevice.objects.create(
            customer=self.customer,
            device_id='probe-1',
            device_type=ProbeDevice.DeviceType.SOS_BUTTON,
            is_active=True,
            latitude=13.756331,
            longitude=100.501762,
        )

    def test_create_alert_routes_to_preferred_pool_and_operator(self):
        alert = create_alert_from_probe(self.probe)

        self.assertEqual(alert.status, Alert.Status.ALERT_RECEIVED)
        self.assertEqual(alert.assigned_pool, self.pool)
        self.assertEqual(alert.assigned_operator, self.operator)
        self.assertEqual(alert.escalation_plan_snapshot, self.contract.escalation_plan)
        self.assertEqual(alert.history.count(), 1)

    def test_probe_heartbeat_api_updates_probe(self):
        client = Client()

        response = client.post(
            '/api/probe/heartbeat/',
            data=json.dumps({'device_id': self.probe.device_id, 'token': self.probe.auth_token, 'battery_level': 91}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.probe.refresh_from_db()
        self.assertTrue(self.probe.is_online)
        self.assertEqual(self.probe.battery_level, 91)

    def test_probe_alert_api_creates_alert(self):
        client = Client()

        response = client.post(
            '/api/probe/alert/',
            data=json.dumps({'device_id': self.probe.device_id, 'token': self.probe.auth_token}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Alert.objects.count(), 1)

    def test_callback_false_alert_closes_immediately(self):
        alert = create_alert_from_probe(self.probe)
        start_callback(alert, self.operator)
        close_from_callback(alert, self.operator, Alert.Status.FALSE_ALERT, notes='Accidental press.')

        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.CLOSED)
        self.assertIsNotNone(alert.closed_at)

    def test_vital_assistance_auto_starts_escalation(self):
        alert = create_alert_from_probe(self.probe)
        start_callback(alert, self.operator)
        mark_assistance_needed(alert, self.operator, Alert.Severity.VITAL)

        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.ESCALATING)
        self.assertEqual(alert.escalation_step, 1)

    def test_escalation_notify_manager_switches_to_manager_intervention(self):
        alert = create_alert_from_probe(self.probe)
        alert.status = Alert.Status.ESCALATING
        alert.escalation_step = 2
        alert.save()

        execute_next_escalation_step(alert)

        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.MANAGER_INTERVENTION)

    def test_only_pool_manager_can_take_over_alert(self):
        alert = create_alert_from_probe(self.probe)
        take_over_alert(alert, self.manager)
        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.MANAGER_INTERVENTION)

        with self.assertRaises(PermissionDenied):
            take_over_alert(alert, self.operator)

    def test_auto_close_resolved_alert(self):
        alert = create_alert_from_probe(self.probe)
        alert.status = Alert.Status.RESOLVED
        alert.resolved_at = timezone.now() - timedelta(minutes=6)
        alert.save()

        self.assertEqual(auto_close_resolved_alerts(), 1)
        alert.refresh_from_db()
        self.assertEqual(alert.status, Alert.Status.CLOSED)

    def test_alert_history_is_immutable(self):
        alert = create_alert_from_probe(self.probe)
        history = AlertHistory.objects.get(alert=alert)
        history.notes = 'changed'

        with self.assertRaises(ValidationError):
            history.save()
