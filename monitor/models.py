from django.db import models

class SensorReading(models.Model):
    SENSOR_CHOICES = [
        ("temperature", "Temperature"), ("humidity", "Humidity"),
        ("water_level", "Water level"), ("solar_energy", "Solar energy"),
    ]
    sensor = models.CharField(max_length=30, choices=SENSOR_CHOICES, db_index=True)
    value = models.FloatField()
    unit = models.CharField(max_length=12, blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        ordering = ["-received_at"]

class Device(models.Model):
    DEVICE_CHOICES = [
        ("fan", "Ventilation fan"), ("humidifier", "Humidifier"),
        ("sprinkler", "Lawn sprinkler"), ("light", "Greenhouse light"),
    ]
    name = models.CharField(max_length=30, choices=DEVICE_CHOICES, unique=True)
    mode = models.CharField(max_length=8, default="AUTO")
    state = models.CharField(max_length=8, default="OFF")
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.name}: {self.state} ({self.mode})"
