import json
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from .simulation_service import apply_automation, set_simulation_active
from .models import SensorReading, Device
from .mqtt_client import publish_message

@login_required
def dashboard(request):
    return render(request, "dashboard.html")

@login_required
@require_GET
def latest_readings(request):
    result = {}
    for sensor in ["temperature", "humidity", "water_level", "solar_energy"]:
        row = SensorReading.objects.filter(sensor=sensor).first()
        result[sensor] = {"value": row.value, "unit": row.unit, "received_at": row.received_at.isoformat()} if row else None
    return JsonResponse(result)

@login_required
@csrf_exempt
@require_POST
def set_sensor_value(request, sensor):
    allowed = {
        "temperature": ("°C", -50, 100),
        "humidity": ("%", 0, 100),
        "water_level": ("cm", 0, 200),
        "solar_energy": ("Wh", 0, 1000),
    }
    if sensor not in allowed:
        return JsonResponse({"error": "Unknown sensor"}, status=404)
    try:
        payload = json.loads(request.body or b"{}")
        value = float(payload["value"])
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid value"}, status=400)
    unit, minimum, maximum = allowed[sensor]
    if value < minimum or value > maximum:
        return JsonResponse({"error": f"Value must be between {minimum} and {maximum}"}, status=400)
    SensorReading.objects.create(sensor=sensor, value=value, unit=unit)
    publish_message(f"greenhouse/sensors/{sensor}", {"value": value})
    apply_automation()
    return JsonResponse({"sensor": sensor, "value": value, "unit": unit})

@login_required
@csrf_exempt
@require_POST
def set_readings(request):
    allowed = {
        "temperature": ("°C", -50, 100),
        "humidity": ("%", 0, 100),
        "water_level": ("cm", 0, 200),
        "solar_energy": ("Wh", 0, 1000),
    }
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    values = {}
    for sensor, (unit, minimum, maximum) in allowed.items():
        if sensor not in payload:
            return JsonResponse({"error": f"Missing {sensor}"}, status=400)
        try:
            value = float(payload[sensor])
        except (TypeError, ValueError):
            return JsonResponse({"error": f"Invalid {sensor}"}, status=400)
        if value < minimum or value > maximum:
            return JsonResponse({"error": f"Invalid range for {sensor}"}, status=400)
        values[sensor] = (value, unit)

    for sensor, (value, unit) in values.items():
        SensorReading.objects.create(sensor=sensor, value=value, unit=unit)
        publish_message(f"greenhouse/sensors/{sensor}", {"value": value})
    apply_automation()
    return JsonResponse({"values": {sensor: value_unit[0] for sensor, value_unit in values.items()}})

@login_required
@csrf_exempt
@require_POST
def set_simulation(request):
    try:
        payload = json.loads(request.body or b"{}")
        active = bool(payload["active"])
    except (KeyError, TypeError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid simulation state"}, status=400)
    set_simulation_active(active)
    publish_message("greenhouse/simulation/control", {"active": active})
    return JsonResponse({"active": active})

@login_required
@require_GET
def device_list(request):
    defaults = ["fan", "humidifier", "sprinkler", "light"]
    for name in defaults:
        Device.objects.get_or_create(name=name)
    return JsonResponse({"devices": list(Device.objects.values("name", "mode", "state", "updated_at"))})

@login_required
@csrf_exempt
@require_POST
def device_command(request, name):
    allowed = {"fan", "humidifier", "sprinkler", "light"}
    if name not in allowed:
        return JsonResponse({"error": "Unknown device"}, status=404)
    try:
        payload = json.loads(request.body or b"{}")
        mode = str(payload.get("mode", "AUTO")).upper()
        if mode not in {"AUTO", "ON", "OFF", "HIGH"}:
            return JsonResponse({"error": "Invalid mode"}, status=400)
        if mode == "HIGH" and name != "fan":
            return JsonResponse({"error": "HIGH is only valid for the fan"}, status=400)
    except (ValueError, TypeError):
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    device, _ = Device.objects.get_or_create(name=name)
    device.mode = mode
    if mode == "ON": device.state = "ON"
    elif mode == "OFF": device.state = "OFF"
    elif mode == "HIGH": device.state = "HIGH"
    device.save()
    publish_message(f"greenhouse/devices/{name}/command", {"mode": mode})
    return JsonResponse({"name": name, "mode": device.mode, "state": device.state})
