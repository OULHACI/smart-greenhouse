import json
import paho.mqtt.publish as publish
from django.conf import settings

def publish_message(topic, payload):
    try:
        publish.single(topic, json.dumps(payload), hostname=settings.MQTT_BROKER_HOST,
                       port=settings.MQTT_BROKER_PORT, qos=1)
        return True
    except Exception as exc:
        # Keep the web interface usable even if the broker is not running.
        print(f"MQTT publish error: {exc}")
        return False
