import json
import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "greenhouse.settings")
django.setup()
import paho.mqtt.client as mqtt
from django.conf import settings
from monitor.models import SensorReading, Device

UNITS = {"temperature": "°C", "humidity": "%", "water_level": "cm", "solar_energy": "Wh"}

def on_connect(client, userdata, flags, reason_code, properties):
    print("MQTT connected:", reason_code)
    client.subscribe("greenhouse/sensors/+", qos=1)
    client.subscribe("greenhouse/devices/+/state", qos=1)

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        parts = msg.topic.split("/")
        if len(parts) == 3 and parts[1] == "sensors":
            sensor = parts[2]
            if sensor in UNITS:
                SensorReading.objects.create(sensor=sensor, value=float(data["value"]),
                                             unit=data.get("unit", UNITS[sensor]))
                print("Saved sensor:", sensor, data["value"])
        elif len(parts) == 4 and parts[1] == "devices" and parts[3] == "state":
            name = parts[2]
            if name in {"fan", "humidifier", "sprinkler", "light"}:
                device, _ = Device.objects.get_or_create(name=name)
                device.state = str(data.get("state", "OFF")).upper()
                device.save()
    except Exception as exc:
        print("Invalid MQTT message:", exc)

def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-django-listener")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, 60)
    client.loop_forever()

if __name__ == "__main__":
    main()
