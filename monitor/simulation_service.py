import random
import threading
import time

from .models import Device, SensorReading

simulation_active = True
simulation_thread = None
current_values = {
    "temperature": 22.0,
    "humidity": 58.0,
    "water_level": 8.0,
    "solar_energy": 65.0,
}


def apply_automation():
    latest = {}
    for sensor in current_values:
        row = SensorReading.objects.filter(sensor=sensor).first()
        if row:
            latest[sensor] = row.value

    for name in ("fan", "humidifier", "sprinkler", "light"):
        device, _ = Device.objects.get_or_create(name=name)
        if device.mode != "AUTO":
            continue

        decision = None
        if name == "fan" and "temperature" in latest:
            if latest["temperature"] > 15:
                decision = "HIGH"
            elif latest["temperature"] < 15:
                decision = "OFF"
        elif name == "humidifier" and "humidity" in latest:
            if latest["humidity"] < 65:
                decision = "ON"
            elif latest["humidity"] > 70:
                decision = "OFF"
        elif name == "sprinkler" and "water_level" in latest:
            if latest["water_level"] < 10:
                decision = "ON"
            elif latest["water_level"] >= 20:
                decision = "OFF"
        elif name == "light" and "solar_energy" in latest:
            if latest["solar_energy"] < 80:
                decision = "ON"
            elif latest["solar_energy"] > 120:
                decision = "OFF"

        if decision is not None and device.state != decision:
            device.state = decision
            device.save(update_fields=["state", "updated_at"])


def run_simulation():
    while True:
        if simulation_active:
            current_values["temperature"] = max(5, min(40, current_values["temperature"] + random.uniform(-1.2, 1.2)))
            current_values["humidity"] = max(25, min(95, current_values["humidity"] + random.uniform(-3, 3)))
            current_values["water_level"] = max(0, min(30, current_values["water_level"] + random.uniform(-1.5, 1.5)))
            current_values["solar_energy"] = max(0, min(180, current_values["solar_energy"] + random.uniform(-8, 8)))

            units = {"temperature": "°C", "humidity": "%", "water_level": "cm", "solar_energy": "Wh"}
            for sensor, value in current_values.items():
                SensorReading.objects.create(sensor=sensor, value=round(value, 1), unit=units[sensor])
            apply_automation()
        time.sleep(5)


def set_simulation_active(active):
    global simulation_active, simulation_thread
    simulation_active = bool(active)
    if simulation_active and simulation_thread is None:
        simulation_thread = threading.Thread(target=run_simulation, daemon=True, name="greenhouse-simulation")
        simulation_thread.start()


set_simulation_active(True)
