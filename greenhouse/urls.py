from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from monitor import views
urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", LogoutView.as_view(next_page="login"), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("api/readings/", views.latest_readings, name="latest_readings"),
    path("api/readings/set/", views.set_readings, name="set_readings"),
    path("api/readings/<str:sensor>/set/", views.set_sensor_value, name="set_sensor_value"),
    path("api/simulation/", views.set_simulation, name="set_simulation"),
    path("api/devices/", views.device_list, name="device_list"),
    path("api/devices/<str:name>/command/", views.device_command, name="device_command"),
]
