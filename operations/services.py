import math
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.utils import timezone

from billing.models import Contract
from customers.models import CustomerNeighbor, CustomerRelative, ProbeDevice
from notifications.models import Notification
from resources.models import NearAmbulance, NearHospital

from .models import OPEN_ALERT_STATUSES, Alert, AlertHistory, OperatorPool


def record_history(alert, actor, previous_status, notes='', changed_fields=None):
    return AlertHistory.objects.create(
        alert=alert,
        actor=actor,
        previous_status=previous_status or '',
        new_status=alert.status,
        changed_fields=changed_fields or {},
        notes=notes,
    )


def active_contract_for_customer(customer):
    return (
        Contract.objects.filter(customer=customer, is_active=True)
        .exclude(payment_status=Contract.PaymentStatus.SUSPENDED)
        .order_by('-start_date', '-id')
        .first()
    )


def authenticate_probe(device_id, token):
    try:
        probe = ProbeDevice.objects.select_related('customer').get(device_id=device_id)
    except ProbeDevice.DoesNotExist as exc:
        raise ValidationError('Unknown probe device.') from exc
    if not probe.is_active:
        raise ValidationError('Probe device is inactive.')
    if probe.auth_token != token:
        raise PermissionDenied('Invalid probe token.')
    if not probe.customer_id:
        raise ValidationError('Probe is not assigned to a beneficiary.')
    return probe


def choose_pool(contract):
    if contract.preferred_pool and contract.preferred_pool.is_active:
        return contract.preferred_pool
    pools = OperatorPool.objects.filter(is_active=True)
    best_pool = None
    best_ratio = None
    for pool in pools:
        active_count = Alert.objects.filter(assigned_pool=pool, status__in=OPEN_ALERT_STATUSES).count()
        capacity = max(pool.max_concurrent_alerts, 1)
        ratio = active_count / capacity
        if best_ratio is None or ratio < best_ratio:
            best_pool = pool
            best_ratio = ratio
    return best_pool


def choose_operator(pool):
    if not pool:
        return None
    return (
        pool.operators.filter(role='OPERATOR', is_active=True)
        .annotate(active_alert_count=Count('assigned_alerts', filter=Q(assigned_alerts__status__in=OPEN_ALERT_STATUSES)))
        .order_by('active_alert_count', 'id')
        .first()
    )


def create_alert_from_probe(probe, alert_type=Alert.AlertType.EMERGENCY):
    contract = active_contract_for_customer(probe.customer)
    if not contract:
        Notification.objects.create(
            recipient=probe.customer.contractor,
            channel=Notification.Channel.SYSTEM,
            subject='Probe alert rejected',
            body=f'No active contract found for probe {probe.device_id}.',
        )
        raise ValidationError('No active contract found for probe beneficiary.')

    pool = choose_pool(contract)
    operator = choose_operator(pool)
    alert = Alert.objects.create(
        probe=probe,
        customer=probe.customer,
        contract=contract,
        alert_type=alert_type,
        assigned_pool=pool,
        assigned_operator=operator,
        assigned_at=timezone.now() if operator else None,
        escalation_plan_snapshot=contract.escalation_plan,
        latitude=probe.latitude or probe.customer.latitude,
        longitude=probe.longitude or probe.customer.longitude,
    )
    record_history(alert, None, '', notes='Alert received from probe.')
    if pool:
        for user in pool.operators.filter(is_active=True):
            Notification.objects.create(
                recipient=user,
                channel=Notification.Channel.ADMIN,
                subject='New emergency alert',
                body=f'Alert {alert.id} assigned to pool {pool.name}.',
                related_alert=alert,
            )
    return alert


def transition(alert, new_status, actor=None, notes='', changed_fields=None):
    previous = alert.status
    alert.status = new_status
    alert.save()
    record_history(alert, actor, previous, notes=notes, changed_fields=changed_fields)
    return alert


def start_callback(alert, actor):
    if alert.status != Alert.Status.ALERT_RECEIVED:
        raise ValidationError('Callback can only start from ALERT_RECEIVED.')
    if actor.role != actor.Role.OPERATOR:
        raise PermissionDenied('Only operators can start callbacks.')
    alert.callback_started_at = timezone.now()
    alert.assigned_operator = alert.assigned_operator or actor
    alert.status = Alert.Status.CALLING_BACK
    alert.save()
    record_history(alert, actor, Alert.Status.ALERT_RECEIVED, notes='Callback started.')
    return alert


def close_from_callback(alert, actor, status, notes=''):
    if alert.status != Alert.Status.CALLING_BACK:
        raise ValidationError('Callback result can only be set from CALLING_BACK.')
    if status not in {Alert.Status.FALSE_ALERT, Alert.Status.NO_ASSISTANCE}:
        raise ValidationError('Invalid callback close status.')
    transition(alert, status, actor=actor, notes=notes)
    alert.closed_at = timezone.now()
    alert.status = Alert.Status.CLOSED
    alert.callback_result = status
    alert.callback_notes = notes
    alert.save()
    record_history(alert, actor, status, notes='Closed immediately after callback result.')
    return alert


def mark_assistance_needed(alert, actor, severity, notes=''):
    if alert.status != Alert.Status.CALLING_BACK:
        raise ValidationError('Assistance can only be requested from CALLING_BACK.')
    if severity not in Alert.Severity.values:
        raise ValidationError('Invalid severity.')
    alert.severity = severity
    alert.callback_result = Alert.Status.ASSISTANCE_NEEDED
    alert.callback_notes = notes
    alert.status = Alert.Status.ASSISTANCE_NEEDED
    alert.save()
    record_history(alert, actor, Alert.Status.CALLING_BACK, notes=notes, changed_fields={'severity': severity})
    if severity == Alert.Severity.VITAL:
        start_escalation(alert, actor=None, notes='Vital severity auto-escalation.')
    return alert


def mark_no_reply(alert, actor=None, notes=''):
    if alert.status != Alert.Status.CALLING_BACK:
        raise ValidationError('NO_REPLY can only be set from CALLING_BACK.')
    transition(alert, Alert.Status.NO_REPLY, actor=actor, notes=notes)
    return start_escalation(alert, actor=None, notes='No reply auto-escalation.')


def start_escalation(alert, actor=None, notes=''):
    if alert.status not in {Alert.Status.ASSISTANCE_NEEDED, Alert.Status.NO_REPLY}:
        raise ValidationError('Escalation can only start from ASSISTANCE_NEEDED or NO_REPLY.')
    previous = alert.status
    alert.status = Alert.Status.ESCALATING
    alert.escalating_started_at = timezone.now()
    alert.escalation_step = 1
    alert.save()
    record_history(alert, actor, previous, notes=notes)
    return alert


def take_over_alert(alert, manager, notes=''):
    if manager.role != manager.Role.MANAGER:
        raise PermissionDenied('Only managers can take over alerts.')
    if not alert.assigned_pool or alert.assigned_pool.manager_id != manager.id:
        raise PermissionDenied('Manager can only take over alerts in their pool.')
    return transition(alert, Alert.Status.MANAGER_INTERVENTION, actor=manager, notes=notes)


def resolve_alert(alert, actor, notes):
    if not notes:
        raise ValidationError('Resolution notes are required.')
    allowed = {Alert.Status.INTERVENTION_ACTIVE, Alert.Status.FOLLOW_UP, Alert.Status.MANAGER_INTERVENTION}
    if alert.status not in allowed:
        raise ValidationError('Alert cannot be resolved from current status.')
    alert.resolution_notes = notes
    alert.resolved_at = timezone.now()
    alert.status = Alert.Status.RESOLVED
    alert.save()
    record_history(alert, actor, '', notes=notes)
    return alert


def auto_close_resolved_alerts(now=None):
    now = now or timezone.now()
    cutoff = now - timedelta(minutes=5)
    count = 0
    for alert in Alert.objects.filter(status=Alert.Status.RESOLVED, resolved_at__lte=cutoff, closed_at__isnull=True):
        alert.status = Alert.Status.CLOSED
        alert.closed_at = now
        alert.save()
        record_history(alert, None, Alert.Status.RESOLVED, notes='Auto-closed after resolution timeout.')
        count += 1
    return count


def detect_probe_timeouts(now=None):
    now = now or timezone.now()
    cutoff = now - timedelta(minutes=5)
    count = 0
    probes = ProbeDevice.objects.filter(is_active=True, is_online=True, last_heartbeat__lt=cutoff)
    for probe in probes:
        probe.is_online = False
        probe.save(update_fields=['is_online', 'updated_at'])
        try:
            create_alert_from_probe(probe, alert_type=Alert.AlertType.PROBE_OFFLINE)
        except ValidationError:
            pass
        count += 1
    return count


def haversine_km(lat1, lon1, lat2, lon2):
    radius_km = 6371
    lat1, lon1, lat2, lon2 = map(lambda value: math.radians(float(value)), [lat1, lon1, lat2, lon2])
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def nearest_resource(queryset, alert):
    if alert.latitude is None or alert.longitude is None:
        return None
    best = None
    best_distance = None
    for resource in queryset:
        distance = haversine_km(alert.latitude, alert.longitude, resource.latitude, resource.longitude)
        if distance <= 10 and (best_distance is None or distance < best_distance):
            best = resource
            best_distance = distance
    return best


def execute_next_escalation_step(alert):
    if alert.status != Alert.Status.ESCALATING:
        raise ValidationError('Alert is not escalating.')
    if not alert.escalation_plan_snapshot or alert.escalation_step > len(alert.escalation_plan_snapshot):
        alert.status = Alert.Status.INTERVENTION_ACTIVE
        alert.intervention_started_at = timezone.now()
        alert.save()
        record_history(alert, None, Alert.Status.ESCALATING, notes='Escalation plan exhausted.')
        return alert

    step = alert.escalation_plan_snapshot[alert.escalation_step - 1]
    action = step['action']
    notes = f'Executed escalation step {alert.escalation_step}: {action}.'
    if action == 'CALL_RELATIVE' and not CustomerRelative.objects.filter(customer=alert.customer).exists():
        notes += ' No relative found.'
    elif action == 'CALL_NEIGHBOR' and not CustomerNeighbor.objects.filter(customer=alert.customer).exists():
        notes += ' No neighbor found.'
    elif action == 'DISPATCH_AMBULANCE' and not nearest_resource(NearAmbulance.objects.filter(is_active=True), alert):
        notes += ' No ambulance within 10km.'
    elif action == 'DISPATCH_HOSPITAL' and not nearest_resource(NearHospital.objects.filter(is_active=True), alert):
        notes += ' No hospital within 10km.'
    elif action == 'NOTIFY_MANAGER':
        if alert.assigned_pool and alert.assigned_pool.manager:
            Notification.objects.create(
                recipient=alert.assigned_pool.manager,
                channel=Notification.Channel.ADMIN,
                subject='Manager intervention required',
                body=f'Alert {alert.id} reached NOTIFY_MANAGER.',
                related_alert=alert,
            )
        alert.status = Alert.Status.MANAGER_INTERVENTION
        alert.save()
        record_history(alert, None, Alert.Status.ESCALATING, notes=notes)
        return alert

    alert.escalation_step += 1
    alert.save()
    record_history(alert, None, Alert.Status.ESCALATING, notes=notes, changed_fields={'escalation_step': alert.escalation_step})
    if alert.escalation_step > len(alert.escalation_plan_snapshot):
        alert.status = Alert.Status.INTERVENTION_ACTIVE
        alert.intervention_started_at = timezone.now()
        alert.save()
        record_history(alert, None, Alert.Status.ESCALATING, notes='Escalation plan exhausted.')
    return alert
