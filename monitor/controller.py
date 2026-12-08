"""
Smart Greenhouse automatic controller.

Subscribes to simulated sensor readings and device commands.
Applies the project thresholds, keeps the previous state in the intermediate
ranges, publishes device states over MQTT, and persists them in Django/SQLite.
"""
import json
import os
import django
import paho.mqtt.client as mqtt

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "greenhouse.settings")
django.setup()

from django.conf import settings
from monitor.models import Device

SENSOR_TOPICS = {
    "temperature": "greenhouse/sensors/temperature",
    "humidity": "greenhouse/sensors/humidity",
    "water_level": "greenhouse/sensors/water_level",
    "solar_energy": "greenhouse/sensors/solar_energy",
}
DEVICE_NAMES = ("fan", "humidifier", "sprinkler", "light")

# Last known values/states. Intermediate ranges deliberately preserve state.
readings = {}
modes = {name: "AUTO" for name in DEVICE_NAMES}
states = {name: "OFF" for name in DEVICE_NAMES}

def load_saved_devices():
    for name in DEVICE_NAMES:
        obj, _ = Device.objects.get_or_create(name=name)
        modes[name] = obj.mode
        states[name] = obj.state

def save_device(name):
    obj, _ = Device.objects.get_or_create(name=name)
    obj.mode = modes[name]
    obj.state = states[name]
    obj.save()

def publish_state(client, name):
    payload = {"mode": modes[name], "state": states[name]}
    client.publish(
        f"greenhouse/devices/{name}/state",
        json.dumps(payload),
        qos=1,
        retain=True,
    )
    save_device(name)
    print(f"[DEVICE] {name}: {states[name]} (mode={modes[name]})")

def automatic_decision(device):
    """Return a new state, or None when the current state must be retained."""
    if device == "fan" and "temperature" in readings:
        value = readings["temperature"]
        if value > 15:
            return "HIGH"
        if value < 15:
            return "OFF"
    elif device == "humidifier" and "humidity" in readings:
        value = readings["humidity"]
        if value < 65:
            return "ON"
        if value > 70:
            return "OFF"
    elif device == "sprinkler" and "water_level" in readings:
        value = readings["water_level"]
        if value < 10:
            return "ON"
        if value >= 20:
            return "OFF"
    elif device == "light" and "solar_energy" in readings:
        value = readings["solar_energy"]
        if value < 80:
            return "ON"
        if value > 120:
            return "OFF"
    return None

def apply_automation(client):
    for name in DEVICE_NAMES:
        if modes[name] != "AUTO":
            continue
        decision = automatic_decision(name)
        # None means an intermediate threshold range: keep previous state.
        if decision is not None and decision != states[name]:
            states[name] = decision
            publish_state(client, name)

def on_connect(client, userdata, flags, reason_code, properties):
    print("[MQTT] Connected:", reason_code)
    client.subscribe("greenhouse/sensors/+", qos=1)
    client.subscribe("greenhouse/devices/+/command", qos=1)
    for name in DEVICE_NAMES:
        publish_state(client, name)

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        parts = msg.topic.split("/")

        if len(parts) == 3 and parts[1] == "sensors":
            sensor = parts[2]
            if sensor in SENSOR_TOPICS:
                readings[sensor] = float(data["value"])
                print(f"[SENSOR] {sensor}: {readings[sensor]}")
                apply_automation(client)

        elif len(parts) == 4 and parts[1] == "devices" and parts[3] == "command":
            name = parts[2]
            if name not in DEVICE_NAMES:
                return
            mode = str(data.get("mode", "AUTO")).upper()
            allowed = {"AUTO", "ON", "OFF"}
            if name == "fan":
                allowed.add("HIGH")
            if mode not in allowed:
                print("[MQTT] Ignored invalid device mode:", mode)
                return

            modes[name] = mode
            if mode == "ON":
                states[name] = "ON"
            elif mode == "OFF":
                states[name] = "OFF"
            elif mode == "HIGH":
                states[name] = "HIGH"
            else:  # AUTO: immediately recalculate from the latest known reading
                decision = automatic_decision(name)
                if decision is not None:
                    states[name] = decision
            publish_state(client, name)

    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print("[MQTT] Invalid message:", exc)

def main():
    load_saved_devices()
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="greenhouse-auto-controller",
    )
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, 60)
    print("[CONTROLLER] Waiting for sensor values and device commands...")
    client.loop_forever()

if __name__ == "__main__":
    main()
