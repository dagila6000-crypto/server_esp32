import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .services import authenticate_probe, create_alert_from_probe


def json_body(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError as exc:
        raise ValidationError('Invalid JSON body.') from exc


def error_response(exc, status=400):
    return JsonResponse({'error': str(exc)}, status=status)


@csrf_exempt
@require_POST
def heartbeat(request):
    try:
        data = json_body(request)
        probe = authenticate_probe(data.get('device_id'), data.get('token'))
        probe.mark_heartbeat(
            battery_level=data.get('battery_level'),
            signal_strength=data.get('signal_strength'),
            firmware=data.get('firmware'),
            latitude=data.get('latitude'),
            longitude=data.get('longitude'),
        )
        return JsonResponse({'status': 'ok', 'device_id': probe.device_id})
    except PermissionDenied as exc:
        return error_response(exc, status=403)
    except ValidationError as exc:
        return error_response(exc, status=400)


@csrf_exempt
@require_POST
def alert_signal(request):
    try:
        data = json_body(request)
        probe = authenticate_probe(data.get('device_id'), data.get('token'))
        alert = create_alert_from_probe(probe)
        return JsonResponse({'status': 'accepted', 'alert_id': alert.id})
    except PermissionDenied as exc:
        return error_response(exc, status=403)
    except ValidationError as exc:
        return error_response(exc, status=400)
