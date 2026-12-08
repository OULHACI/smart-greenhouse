from django.contrib import admin
from .models import SensorReading, Device
admin.site.register(SensorReading)
admin.site.register(Device)
