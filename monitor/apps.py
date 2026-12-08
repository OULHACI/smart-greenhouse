from django.apps import AppConfig
class MonitorConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "monitor"
    def ready(self):
        import os
        if os.getenv("RENDER"):
            import monitor.simulation_service
