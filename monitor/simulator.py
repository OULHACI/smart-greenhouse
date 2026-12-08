import json, random, time
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="greenhouse-simulator")
commands = {"fan": "OFF", "humidifier": "OFF", "sprinkler": "OFF", "light": "OFF"}
simulation_active = True

def on_message(client, userdata, msg):
    global simulation_active
    try:
        data = json.loads(msg.payload.decode())
        if msg.topic == "greenhouse/simulation/control":
            simulation_active = bool(data.get("active", True))
            print("Simulation:", "active" if simulation_active else "pausee")
            return
        device = msg.topic.split("/")[2]
        mode = data.get("mode", "AUTO")
        if mode in ("ON", "OFF", "HIGH"):
            commands[device] = mode
        print("Commande reçue:", device, mode)
    except Exception as e:
        print("Message ignoré:", e)

client.on_message = on_message
client.connect(BROKER, 1883, 60)
client.subscribe("greenhouse/devices/+/command")
client.subscribe("greenhouse/simulation/control")
client.loop_start()
try:
    temperature, humidity, water, solar = 22, 58, 8, 65
    while True:
        temperature = max(5, min(40, temperature + random.uniform(-1.2, 1.2)))
        humidity = max(25, min(95, humidity + random.uniform(-3, 3)))
        water = max(0, min(30, water + random.uniform(-1.5, 1.5)))
        solar = max(0, min(180, solar + random.uniform(-8, 8)))
        values = {"temperature": temperature, "humidity": humidity,
                  "water_level": water, "solar_energy": solar}
        if simulation_active:
            for sensor, value in values.items():
                client.publish(f"greenhouse/sensors/{sensor}",
                               json.dumps({"value": round(value, 1)}), qos=1)
            print("Mesures envoyées:", {k: round(v,1) for k,v in values.items()})
        time.sleep(5)
except KeyboardInterrupt:
    pass
finally:
    client.loop_stop()
    client.disconnect()
